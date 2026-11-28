"""Compare a PC installation with a local PlayGTA5 resource manifest."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path, PurePosixPath
import stat
import struct

from check_data import read_manifest, VERSION


def key(name):
    return name.replace("\\", "/").casefold()


def list_files(root, errors):
    for directory, folders, names in os.walk(root, onerror=lambda error: errors.append(str(error))):
        folder = Path(directory)
        folders[:] = [name for name in sorted(folders) if not is_link(folder / name, errors)]
        for name in sorted(names):
            path = folder / name
            try:
                info = path.lstat()
                if regular(info):
                    yield path, info.st_size
            except OSError as error:
                errors.append(str(error))


def is_link(path, errors):
    try:
        info = path.lstat()
        return bool(stat.S_ISLNK(info.st_mode)
                    or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except OSError as error:
        errors.append(str(error))
        return True


def regular(info):
    return stat.S_ISREG(info.st_mode) and not (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def inspect_archive(path, size, relative):
    try:
        with path.open("rb") as stream:
            header = stream.read(16)
            result = {"magic": header[:4].decode("ascii", errors="replace")}
            if len(header) != 16 or header[:4] != b"7FPR":
                return {**result, "index_status": "unsupported_header"}, []
            _, count, names_size, marker = struct.unpack("<4I", header)
            result.update(toc_entries=count, names_table_bytes=names_size,
                          toc_marker=f"0x{marker:08x}")
            if marker not in (0, 0x4E45504F):
                return {**result, "index_status": "protected_or_unknown"}, []
            if not 0 < count <= 2**20 or names_size > 16 * 2**20 or 16 + count * 16 + names_size > size:
                raise ValueError("invalid table size")
            table = stream.read(count * 16)
            names = stream.read(names_size)
            if len(table) != count * 16 or len(names) != names_size:
                raise ValueError("truncated table")
    except (OSError, ValueError) as error:
        return {"index_status": "unreadable", "index_error": str(error)}, []

    try:
        hits = []
        pending = [(0, "")]
        seen = {0}
        while pending:
            index, parent = pending.pop()
            row = table[index * 16:(index + 1) * 16]
            is_directory = struct.unpack_from("<I", row, 4)[0] == 0x7FFFFF00
            if index == 0:
                if not is_directory:
                    raise ValueError("missing root directory")
                inner = ""
            else:
                name_offset = int.from_bytes(row[:4 if is_directory else 2], "little")
                end = names.find(b"\0", name_offset)
                if end == -1:
                    raise ValueError("invalid name offset")
                name = names[name_offset:end].decode("utf-8", errors="replace")
                if not name or name in (".", "..") or "/" in name or "\\" in name:
                    raise ValueError("invalid entry name")
                inner = f"{parent}/{name}" if parent else name
            if is_directory:
                first, children = struct.unpack_from("<II", row, 8)
                if first + children > count:
                    raise ValueError("invalid directory range")
                for child in range(first, first + children):
                    if child in seen:
                        raise ValueError("cyclic or shared entry")
                    seen.add(child)
                    pending.append((child, inner))
            else:
                hits.append({"archive": relative, "path": inner, "source": "open_rpf7_toc"})
        if len(seen) != count:
            raise ValueError("entries outside the directory tree")
        return {**result, "index_status": "open_toc_listed"}, hits
    except ValueError as error:
        return {**result, "index_status": "unreadable", "index_error": str(error)}, []


def read_archive_hits(index_path, root, archive_paths):
    if index_path is None:
        return {}
    rows = json.loads(index_path.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list):
        raise ValueError("Ожидается массив результатов rage search --json.")
    hits = defaultdict(list)
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Некорректная запись в индексе архивов.")
        archive, inner = row.get("archive"), row.get("path")
        if not isinstance(archive, str) or not isinstance(inner, str):
            raise ValueError("У архивной записи должны быть archive и path.")
        outer = (root / archive).resolve()
        if not outer.is_relative_to(root):
            raise ValueError(f"Архив индекса вне выбранной установки: {archive}")
        relative = outer.relative_to(root).as_posix()
        if relative.casefold() not in archive_paths:
            raise ValueError(f"Архив из индекса отсутствует в инвентаре: {archive}")
        inner_key = key(inner)
        hits[inner_key.rsplit("/", 1)[-1]].append(
            {"archive": relative, "path": inner, "reported_size": row.get("size"), "source": "imported_index"}
        )
    return hits


def inventory(root, manifest_path, index_path=None):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Выберите папку установленной GTA V.")
    manifest = read_manifest(manifest_path)
    if manifest.get("version") != VERSION or manifest.get("mount") != "/game/":
        raise ValueError("Для сравнения нужен PlayGTA5 manifest версии 1791169379-5814.")
    errors = []
    archives = []
    loose = defaultdict(list)
    hits = defaultdict(list)
    for path, size in list_files(root, errors):
        name = path.relative_to(root).as_posix()
        loose[path.name.casefold()].append({"path": name, "size": size})
        if path.suffix.casefold() == ".rpf":
            metadata, entries = inspect_archive(path, size, name)
            archives.append({"path": name, "size": size, **metadata})
            for hit in entries:
                hits[key(hit["path"]).rsplit("/", 1)[-1]].append(hit)
    executables = [item["path"] for name in ("gta5.exe", "gta5_enhanced.exe")
                   for item in loose[name] if "/" not in item["path"]]

    imported = read_archive_hits(index_path, root, {row["path"].casefold() for row in archives})
    for basename, entries in imported.items():
        hits[basename].extend(entries)
    results = []
    for file_id, entry in enumerate(manifest["files"]):
        if (not isinstance(entry, list) or len(entry) < 2 or not isinstance(entry[0], str)
                or type(entry[1]) is not int or entry[1] < 0):
            raise ValueError(f"Некорректная запись манифеста: {file_id}")
        name, size = entry[:2]
        basename = PurePosixPath(name).name.casefold()
        candidates = loose.get(basename, [])
        exact = [item for item in candidates if item["size"] == size]
        archive_hits = hits.get(basename, [])
        suffix = "/" + name.casefold()
        path_hits = [hit for hit in archive_hits if key(hit["path"]) == name.casefold()
                     or key(hit["path"]).endswith(suffix)]
        if exact:
            status = "loose_name_size_match"
        elif path_hits:
            status = "archive_path_reported"
        elif archive_hits:
            status = "archive_name_candidate"
        elif candidates:
            status = "loose_name_wrong_size"
        else:
            status = "not_found_in_available_inventory"
        results.append({"id": file_id, "path": name, "size": size, "status": status,
                        "loose_candidates": candidates, "archive_path_hits": path_hits,
                        "archive_name_candidates": archive_hits})

    return {
        "installation": str(root), "executables": executables,
        "manifest_version": VERSION, "archive_index_imported": index_path is not None,
        "byte_identity_verified": False, "archive_coverage_verified": False,
        "counts": dict(Counter(item["status"] for item in results)),
        "scan_errors": errors, "archives": archives, "files": results,
    }


def main():
    import tkinter as tk
    from tkinter import filedialog, messagebox

    ui = tk.Tk()
    ui.withdraw()
    try:
        install = filedialog.askdirectory(title="Выберите папку установленной GTA V", mustexist=True)
        if not install:
            return
        manifest = filedialog.askopenfilename(title="Выберите эталонный data-manifest.json",
                                              filetypes=[("JSON", "*.json")])
        if not manifest:
            return
        index = ""
        if messagebox.askyesno("Индекс архивов", "Импортировать готовый JSON-индекс rage search?"):
            index = filedialog.askopenfilename(title="Выберите JSON-индекс архивов",
                                               filetypes=[("JSON", "*.json")])
            if not index:
                return
        destination = filedialog.asksaveasfilename(title="Сохранить отчёт вне папки GTA V",
                                                  initialdir=Path.home(), defaultextension=".json",
                                                  initialfile="gta-v-inventory.json")
        if not destination:
            return
        target = Path(destination).resolve()
        if target.is_relative_to(Path(install).resolve()):
            raise ValueError("Отчёт нужно сохранить вне выбранной папки GTA V.")
        report = inventory(Path(install), Path(manifest), Path(index) if index else None)
        with target.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False)
        messagebox.showinfo("Инвентаризация завершена",
                            f"Архивов на диске: {len(report['archives'])}\n"
                            f"Совпадений имени и размера: {report['counts'].get('loose_name_size_match', 0)}\n"
                            f"Отчёт: {target}")
    except (OSError, ValueError, RuntimeError) as error:
        messagebox.showerror("Ошибка инвентаризации", str(error))
    finally:
        ui.destroy()


if __name__ == "__main__":
    main()
