"""Bind and relocate checkpoint assets without inheriting mechanical acceptance."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from .assembly_evidence import snapshot_files
from .common import digest


def local_path(directory, relative, folder=None):
    directory = Path(directory).resolve()
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ValueError("Checkpoint asset needs a relative local path")
    path = (directory / relative).resolve()
    boundary = directory / folder if folder else directory
    if path == boundary or not path.is_relative_to(boundary):
        raise ValueError("Checkpoint asset path escaped its directory")
    return path


def legacy_empty_import(directory, state, relative):
    """Old importers never created an empty extraction directory."""
    if ("checkpoint_assets" in state or Path(relative) != Path("packages/import")
            or not state.get("source_archive")):
        return False
    archive = local_path(directory, state["source_archive"], "sources")
    if not archive.is_file():
        return False
    with ZipFile(archive) as stream:
        return not any(item.filename.replace("\\", "/").lower().startswith("customparts/")
            and item.filename.lower().endswith((".dat", ".ldr", ".conn", ".col"))
            for item in stream.infolist())


def asset_snapshot(directory, state):
    directory = Path(directory).resolve()
    paths = set()
    for relative in state.get("packages", []):
        package = local_path(directory, relative, "packages")
        if not package.is_dir():
            if not package.exists() and legacy_empty_import(directory, state, relative):
                continue
            raise ValueError("Checkpoint package directory is missing")
        for path in package.rglob("*"):
            if path.is_file():
                paths.add(local_path(directory, path.relative_to(directory).as_posix(), "packages"))
    if state.get("source_archive"):
        paths.add(local_path(directory, state["source_archive"], "sources"))
    for key, record in state.get("module_expansions", {}).items():
        path = local_path(directory, record["file"], "module-expansions")
        if path.name != key + ".json":
            raise ValueError("Checkpoint expansion manifest identity differs from its filename")
        paths.add(path)
    if any(not path.is_file() for path in paths):
        raise ValueError("Checkpoint asset is missing")
    return [dict(file=path.relative_to(directory).as_posix(), sha256=digest(path)) for path in sorted(paths)]


def validate_assets(directory, state):
    current = asset_snapshot(directory, state)
    if "checkpoint_assets" in state and state["checkpoint_assets"] != current:
        raise ValueError("Checkpoint assets are missing, changed or unexpectedly added")
    return current


def checkpoint_files(directory):
    directory = Path(directory).resolve()
    paths = {"state.json", "module-tasks.json"}
    states = [json.loads((directory / "state.json").read_text(encoding="utf-8"))]
    for path in sorted((directory / "module-candidates").glob("*/*/candidate.json")):
        snapshot = path.parent / "state.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("id") != path.parent.name or record.get("module") != path.parent.parent.name:
            raise ValueError("Checkpoint candidate identity differs from its local directory")
        if not snapshot.is_file() or digest(snapshot) != record["snapshot_sha256"]:
            raise ValueError("Checkpoint candidate snapshot changed")
        paths.update(item.relative_to(directory).as_posix() for item in (path, snapshot))
        states.append(json.loads(snapshot.read_text(encoding="utf-8")))
    for state in states:
        paths.update(item["file"] for item in validate_assets(directory, state))
    return {relative: digest(local_path(directory, relative)) for relative in sorted(paths)}


def copy_assets(source, destination, state, *, checkpoint=None, namespace=None):
    """Keep original manifests verbatim; bind current dependencies separately."""
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination or source.is_relative_to(destination) or destination.is_relative_to(source):
        raise ValueError("Checkpoint asset transfer needs independent directories")
    if namespace is not None and not re.fullmatch(r"[A-Za-z0-9_-]{1,160}", namespace):
        raise ValueError("Invalid checkpoint asset namespace")
    assets = validate_assets(source, state)
    changed = deepcopy(state)

    def relocated(relative):
        parts = Path(relative).parts
        return Path(parts[0], namespace, *parts[1:]).as_posix() if namespace else relative

    for relative in state.get("packages", []):
        local_path(destination, relocated(relative), "packages").mkdir(parents=True, exist_ok=True)
    for item in assets:
        if checkpoint:
            checkpoint()
        original = local_path(source, item["file"])
        target = local_path(destination, relocated(item["file"]))
        data = original.read_bytes()
        if sha256(data).hexdigest() != item["sha256"]:
            raise ValueError("Source checkpoint asset changed during transfer")
        if target.exists() and (not target.is_file() or digest(target) != item["sha256"]):
            raise ValueError("Destination checkpoint asset already differs")
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        if digest(target) != item["sha256"]:
            raise ValueError("Copied checkpoint asset differs")
    if validate_assets(source, state) != assets:
        raise ValueError("Source checkpoint assets changed during transfer")
    changed["packages"] = [relocated(relative) for relative in state.get("packages", [])]
    if state.get("source_archive"):
        changed["source_archive"] = relocated(state["source_archive"])
    changed["checkpoint_assets"] = [dict(item, file=relocated(item["file"])) for item in assets]
    for key, record in changed.get("module_expansions", {}).items():
        original_records = record.get("recovery_evidence", {}).get("files", record["manifest"]["evidence_files"])
        paths = []
        for item in original_records:
            path = Path(item["file"]).resolve()
            if path.is_relative_to(source):
                relative = path.relative_to(source).as_posix()
                if relative not in {asset["file"] for asset in assets}:
                    raise ValueError("Expansion dependency is not a bound checkpoint asset")
                path = local_path(destination, relocated(relative))
            paths.append(path)
        record["recovery_evidence"] = dict(
            source_manifest_sha256=digest(local_path(source, record["file"])),
            files=snapshot_files(paths), original_native_status="historical_only",
            current_native_status="unverified", reason="executor_revision_requires_native_recheck")
        record["file"] = relocated(record["file"])
    empty_imports = [relative for relative in state.get("packages", [])
        if not local_path(source, relative, "packages").exists() and legacy_empty_import(source, state, relative)]
    return changed, dict(files=assets, source_assets_bound="checkpoint_assets" in state,
        reconstructed_empty_imports=empty_imports,
        source_unchanged=True, acceptance="unverified")
