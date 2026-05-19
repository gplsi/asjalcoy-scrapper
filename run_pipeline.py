import argparse
import json
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
CHANNEL_URL = "https://www.youtube.com/@asjalcoy5528/videos"
MP3_DIR = "mp3"
RAW_INDEX = "index_raw.jsonl"
INDEX = "index.json"

FULLWIDTH_REPLACEMENTS = str.maketrans({
    '"': "＂",
    "*": "＊",
    "/": "／",
    ":": "：",
    "<": "＜",
    ">": "＞",
    "?": "？",
    "\\": "＼",
    "|": "｜",
})


def require_command(command: str) -> None:
    if shutil.which(command) is None:
        raise SystemExit(f"Error: {command} no esta disponible en PATH.")


def console_text(value: str) -> str:
    normalized = unicodedata.normalize("NFC", value)
    encoding = sys.stdout.encoding or "utf-8"
    return normalized.encode(encoding, errors="replace").decode(encoding)


def run_download(args: argparse.Namespace) -> None:
    require_command("yt-dlp")
    require_command("ffmpeg")

    output_dir = BASE_DIR / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    output_template = f"{args.output_dir}/%(title)s.%(ext)s"
    metadata_template = '{"title": %(title)j, "duration": %(duration)j}'

    cmd = [
        "yt-dlp",
        "-f",
        "ba",
        "-x",
        "--js-runtimes",
        "node",
        "--remote-components",
        "ejs:github",
        "--audio-format",
        "mp3",
        "--yes-playlist",
        "--download-archive",
        str(BASE_DIR / args.archive),
        "--print-to-file",
        metadata_template,
        str(BASE_DIR / args.raw_index),
        "-o",
        output_template,
    ]

    if args.cookies_from_browser:
        cmd.extend(["--cookies-from-browser", args.cookies_from_browser])
    elif args.cookies_file:
        cmd.extend(["--cookies", str(Path(args.cookies_file).expanduser())])

    cmd.append(args.channel_url)
    subprocess.run(cmd, cwd=BASE_DIR, check=True)


def load_latest_metadata(raw_index: Path) -> dict[str, dict]:
    latest_by_title: dict[str, dict] = {}
    if not raw_index.exists():
        return latest_by_title

    skipped_lines = 0
    with raw_index.open("r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                skipped_lines += 1
                continue

            title = entry.get("title")
            if not title:
                continue

            latest_by_title[title] = {
                "title": title,
                "duration": entry.get("duration"),
                "path": f"{MP3_DIR}/{title}.mp3",
                "filename": f"{title}.mp3",
            }

    if skipped_lines:
        print(f"Aviso: se han omitido {skipped_lines} lineas invalidas de {raw_index}.")

    return latest_by_title


def run_index(args: argparse.Namespace) -> None:
    raw_index = BASE_DIR / args.raw_index
    output_dir = BASE_DIR / args.output_dir
    index_path = BASE_DIR / args.index

    latest_by_title = load_latest_metadata(raw_index)
    data = []

    for mp3_file in sorted(output_dir.glob("*.mp3"), key=lambda p: p.name.lower()):
        title = mp3_file.stem
        item = dict(latest_by_title.get(title, {
            "title": title,
            "duration": None,
            "path": f"{args.output_dir}/{mp3_file.name}",
            "filename": mp3_file.name,
        }))
        item["path"] = f"{args.output_dir}/{mp3_file.name}"
        item["filename"] = mp3_file.name
        data.append(item)

    index_path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")

    missing_titles = sorted(set(latest_by_title) - {p.stem for p in output_dir.glob("*.mp3")})
    print(f"Indice generado con {len(data)} entradas.")
    print(f"Entradas con metadata pero sin MP3 en disco: {len(missing_titles)}")
    if missing_titles:
        print("Primeras entradas faltantes:", console_text(", ".join(missing_titles[:5])))


def resolve_mp3_path(raw_path: str | None, output_folder: str) -> Path | None:
    if not raw_path:
        return None

    candidate = Path(raw_path)
    if candidate.exists():
        return candidate

    file_name = Path(raw_path).name
    output_dir = Path(output_folder)
    candidate = output_dir / file_name
    if candidate.exists():
        return candidate

    sanitized_name = file_name.translate(FULLWIDTH_REPLACEMENTS)
    candidate = output_dir / sanitized_name
    if candidate.exists():
        return candidate

    for existing_file in output_dir.glob("*.mp3"):
        if existing_file.stem == Path(file_name).stem:
            return existing_file

    return None


def run_clean(args: argparse.Namespace) -> None:
    json_path = BASE_DIR / args.index
    output_dir = BASE_DIR / args.output_dir
    output_index = BASE_DIR / args.output_index

    if not json_path.exists():
        raise SystemExit(f"Error: No se encuentra el archivo {args.index}")

    if not output_dir.exists():
        raise SystemExit(f"Error: No se encuentra la carpeta {args.output_dir}")

    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Error: El formato de {args.index} no es valido.") from exc

    clean_index = []
    total_seconds = 0
    short_found = 0
    short_missing = 0

    for item in data:
        duration = item.get("duration")
        duration = duration if isinstance(duration, (int, float)) else 0

        if duration >= args.min_duration:
            clean_index.append(item)
            total_seconds += duration
            continue

        file_path = resolve_mp3_path(item.get("path"), str(output_dir))
        if file_path is not None:
            short_found += 1
            if not args.keep_files:
                file_path.unlink()
        else:
            short_missing += 1

    output_index.write_text(json.dumps(clean_index, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")

    action = "descartados del indice" if args.keep_files else "eliminados del disco"
    print("-" * 30)
    print("LIMPIEZA COMPLETADA")
    print("-" * 30)
    print(f"Audios {action} (< {args.min_duration} s): {short_found}")
    print(f"Audios cortos no encontrados en disco: {short_missing}")
    print(f"Audios restantes en el indice: {len(clean_index)}")
    print(f"Duracion total del dataset: {total_seconds / 60:.2f} minutos")
    print(f"Archivo '{args.output_index}' generado con exito.")


def run_all(args: argparse.Namespace) -> None:
    run_download(args)
    run_index(args)
    run_clean(args)


def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{prompt}{suffix}: ").strip()
    return value or default


def interactive_args(parser: argparse.ArgumentParser) -> argparse.Namespace:
    print("Selecciona una accion:")
    print("  1. Descargar canal")
    print("  2. Generar indice")
    print("  3. Limpiar audios cortos")
    print("  4. Ejecutar descarga + indice + limpieza")
    choice = ask("Opcion", "4")

    command_by_choice = {
        "1": "download",
        "2": "index",
        "3": "clean",
        "4": "all",
    }
    command = command_by_choice.get(choice, choice)
    argv = [command]

    if command in {"download", "all"}:
        browser = ask("Cookies desde navegador (chrome/firefox/edge, vacio para fichero)", "")
        if browser:
            argv.extend(["--cookies-from-browser", browser])
        else:
            cookies_file = ask("Fichero de cookies, si aplica", "")
            if cookies_file:
                argv.extend(["--cookies-file", cookies_file])

    return parser.parse_args(argv)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ejecutor unico para descargar y preparar el dataset de ASJ Alcoi."
    )
    subparsers = parser.add_subparsers(dest="command")

    def add_download_options(command_parser: argparse.ArgumentParser) -> None:
        command_parser.add_argument("--channel-url", default=CHANNEL_URL)
        command_parser.add_argument("--cookies-from-browser", default="")
        command_parser.add_argument("--cookies-file", default="")
        command_parser.add_argument("--output-dir", default=MP3_DIR)
        command_parser.add_argument("--raw-index", default=RAW_INDEX)
        command_parser.add_argument("--archive", default="download_archive.txt")

    download_parser = subparsers.add_parser("download", help="Descarga los MP3 del canal.")
    add_download_options(download_parser)
    download_parser.set_defaults(func=run_download)

    index_parser = subparsers.add_parser("index", help="Genera index.json desde index_raw.jsonl y los MP3.")
    index_parser.add_argument("--raw-index", default=RAW_INDEX)
    index_parser.add_argument("--output-dir", default=MP3_DIR)
    index_parser.add_argument("--index", default=INDEX)
    index_parser.set_defaults(func=run_index)

    clean_parser = subparsers.add_parser("clean", help="Filtra audios por duracion minima.")
    clean_parser.add_argument("--index", default=INDEX)
    clean_parser.add_argument("--output-dir", default=MP3_DIR)
    clean_parser.add_argument("--output-index", default="index_limpio.json")
    clean_parser.add_argument("--min-duration", type=int, default=60)
    clean_parser.add_argument("--keep-files", action="store_true")
    clean_parser.set_defaults(func=run_clean)

    all_parser = subparsers.add_parser("all", help="Ejecuta descarga, indice y limpieza.")
    add_download_options(all_parser)
    all_parser.add_argument("--index", default=INDEX)
    all_parser.add_argument("--output-index", default="index_limpio.json")
    all_parser.add_argument("--min-duration", type=int, default=60)
    all_parser.add_argument("--keep-files", action="store_true")
    all_parser.set_defaults(func=run_all)

    return parser


def main() -> None:
    parser = build_parser()
    args = interactive_args(parser) if len(sys.argv) == 1 else parser.parse_args()
    if not hasattr(args, "func"):
        parser.print_help()
        raise SystemExit(1)

    try:
        args.func(args)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.returncode) from exc


if __name__ == "__main__":
    main()
