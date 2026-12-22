"""Build Windows do executável; gerado pela hen Basic IDE."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / ".hen" / "release" / "release.json"
DIST = ROOT / "dist"
COPY_METADATA_PACKAGES = ['altgraph', 'Jinja2', 'MarkupSafe', 'packaging', 'pefile', 'pyinstaller', 'pyinstaller-hooks-contrib', 'pyinstaller_versionfile', 'pywin32-ctypes', 'PyYAML', 'setuptools']
ADMIN_SCRIPT = "gerador_chaves.py"
ADMIN_MODULE = "gerador_chaves"


def _falhar(mensagem: str, codigo: int = 1) -> None:
    sys.stderr.write(mensagem + "\n")
    raise SystemExit(codigo)


def _proteger_streams() -> None:
    for nome, modo in (("stdout", "w"), ("stderr", "w"), ("stdin", "r")):
        if getattr(sys, nome, None) is None:
            setattr(sys, nome, open(os.devnull, modo, encoding="utf-8", buffering=1))


def _opcoes_processo() -> dict:
    opcoes = {"stdin": subprocess.DEVNULL}
    if sys.stdout is None:
        opcoes["stdout"] = subprocess.DEVNULL
    if sys.stderr is None:
        opcoes["stderr"] = subprocess.DEVNULL
    if sys.platform == "win32":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        opcoes.update(
            startupinfo=startupinfo,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    return opcoes


def _relativo(valor: str, campo: str) -> Path:
    caminho = Path(str(valor or ""))
    if caminho.is_absolute():
        _falhar(f"{campo} deve ser relativo à pasta do projeto.")
    resolvido = (ROOT / caminho).resolve()
    try:
        resolvido.relative_to(ROOT.resolve())
    except ValueError:
        _falhar(f"{campo} não pode sair da pasta do projeto.")
    if not resolvido.exists():
        _falhar(f"{campo} não existe: {valor}")
    return resolvido


def _destino_seguro(valor: str, campo: str) -> str:
    destino = str(valor or ".").replace("\\", "/").strip()
    caminho = Path(destino)
    if caminho.is_absolute() or ".." in caminho.parts:
        _falhar(f"{campo} não pode sair da pasta do executável.")
    return destino or "."


def _eh_gerador_chaves(caminho: str | Path) -> bool:
    return Path(str(caminho).replace("\\", "/")).name.casefold() == ADMIN_SCRIPT


def _modulo_administrativo(valor: str) -> bool:
    return str(valor).strip().rsplit(".", 1)[-1].casefold() == ADMIN_MODULE


def _modulos_seguros(valores) -> list[str]:
    return sorted({
        nome for valor in valores or []
        if (nome := str(valor).strip()) and not _modulo_administrativo(nome)
    })


def _adicionar_dados(comando: list[str], item: dict) -> None:
    if not isinstance(item, dict) or not item.get("origem"):
        return
    origem = _relativo(item["origem"], "Arquivo de dados")
    destino = PurePosixPath(
        _destino_seguro(item.get("destino"), "Destino dos dados")
    )

    if origem.is_file():
        arquivos = [(origem, destino)]
    elif origem.is_dir():
        arquivos = []
        for arquivo in sorted(origem.rglob("*")):
            if not arquivo.is_file() or _eh_gerador_chaves(arquivo.name):
                continue
            try:
                arquivo_seguro = arquivo.resolve()
                arquivo_seguro.relative_to(ROOT.resolve())
            except ValueError:
                _falhar(f"Arquivo de dados fora do projeto: {arquivo}")
            subcaminho = PurePosixPath(arquivo.relative_to(origem).as_posix())
            arquivos.append((arquivo_seguro, destino / subcaminho))
    else:
        return

    for arquivo, destino_arquivo in arquivos:
        if _eh_gerador_chaves(arquivo.name):
            continue
        comando += [
            "--add-data",
            f"{arquivo};{destino_arquivo.as_posix()}",
        ]


def main() -> None:
    _proteger_streams()
    try:
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        _falhar(f"Não foi possível ler release.json: {exc}")

    nome_original = str(config.get("nome") or "").strip()
    if (
        not nome_original
        or nome_original in {".", ".."}
        or any(c in nome_original for c in '<>:"/\\|?*')
        or any(ord(c) < 32 for c in nome_original)
    ):
        _falhar("O nome do executável contém caracteres inválidos.")
    nome = re.sub(r"[^A-Za-z0-9_.-]+", "-", nome_original).strip(".-") or "app"
    entrada = _relativo(config.get("ponto_entrada", "main.py"), "Ponto de entrada")
    if entrada.suffix.lower() != ".py":
        _falhar("O ponto de entrada precisa ser um arquivo .py.")
    if _eh_gerador_chaves(entrada.name):
        _falhar("gerador_chaves.py é administrativo e não pode ser o ponto de entrada.")

    comando = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--name", nome, "--distpath", str(DIST),
              "--workpath", str(ROOT / ".hen" / "release" / "build" / "work"),
        "--exclude-module", ADMIN_MODULE,
    ]
    # O release remoto é sempre um executável Windows standalone, sem instalador.
    comando.append("--onefile")
    comando.append("--console" if config.get("console") else "--windowed")
    for pacote in COPY_METADATA_PACKAGES:
        comando += ["--copy-metadata", pacote]
    icone = config.get("icone")
    if icone:
        comando += ["--icon", str(_relativo(icone, "Ícone"))]
    for item in (
        (config.get("add_data", []) or [])
        + (config.get("arquivos_extra", []) or [])
    ):
        _adicionar_dados(comando, item)
    version_file = ROOT / "VERSION"
    if version_file.is_file():
        comando += ["--add-data", f"{version_file};."]
    for item in _modulos_seguros(config.get("hidden_imports", [])):
        comando += ["--hidden-import", item]
    for item in _modulos_seguros(config.get("collect_submodules", [])):
        comando += ["--collect-submodules", item]
    for item in _modulos_seguros(
        [
            *(config.get("collect_all", []) or []),
            *(config.get("extra_deps", []) or []),
        ]
    ):
        comando += ["--collect-all", item]

    versao = str(config.get("versao") or "0.1.0").strip().lstrip("vV")
    versao_partes = versao.replace("-", ".").split(".")
    versao_partes = (versao_partes + ["0", "0", "0"])[:4]
    versao_partes = [parte if parte.isdigit() else "0" for parte in versao_partes]
    pasta_build = ROOT / ".hen" / "release" / "build"
    pasta_build.mkdir(parents=True, exist_ok=True)
    metadata = pasta_build / "versioninfo.yml"
    metadata.write_text(
        "Version: " + ".".join(versao_partes) + "\n"
        + "FileDescription: " + json.dumps(nome, ensure_ascii=False) + "\n"
        + "InternalName: " + json.dumps(nome, ensure_ascii=False) + "\n"
        + "OriginalFilename: " + json.dumps(nome + ".exe", ensure_ascii=False) + "\n"
        + "ProductName: " + json.dumps(nome, ensure_ascii=False) + "\n"
        + "Translation: 1033, 1200\n",
        encoding="utf-8",
    )
    version_file = pasta_build / "versionfile.txt"
    gerador = subprocess.run(
        [sys.executable, "-m", "pyinstaller_versionfile",
         "--metadata-file", str(metadata), "--outfile", str(version_file)],
        cwd=ROOT, check=False, **_opcoes_processo(),
    )
    if gerador.returncode == 0 and version_file.is_file():
        comando += ["--version-file", str(version_file)]

    comando.append(str(entrada))
    concluido = subprocess.run(
        comando, cwd=ROOT, check=False, **_opcoes_processo()
    )
    if concluido.returncode:
        _falhar("PyInstaller falhou.", concluido.returncode)

    artefato = DIST / f"{nome}.exe"
    if not artefato.is_file():
        _falhar(f"Executável não encontrado: {artefato}")
    sys.stdout.write(f"Artefato pronto: {artefato}\n")


if __name__ == "__main__":
    main()
