"""Build and verify safe package artifacts without reading repository data."""

import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tarfile
import tempfile
import venv
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_FILES = {
    "src/spark_portfolio/__init__.py",
    "src/spark_portfolio/college_classifier.py",
}
SDIST_FILES = PACKAGE_FILES | {
    "README.md", "MANIFEST.in", "pyproject.toml",
    "PKG-INFO", "setup.cfg",
}
EGG_INFO_FILES = {
    "PKG-INFO", "SOURCES.txt", "dependency_links.txt", "entry_points.txt",
    "requires.txt", "top_level.txt",
}
WHEEL_PREFIX = "spark_portfolio/"


def run(args, *, cwd, env):
    subprocess.run(args, cwd=cwd, env=env, check=True)


def build_backend(source, action, output, env):
    backend_function = "build_" + action
    command = [
        sys.executable,
        "-c",
        "import sys; from setuptools.build_meta import " + backend_function
        + "; print(" + backend_function + "(sys.argv[1]))",
        str(output),
    ]
    run(command, cwd=source, env=env)


def safe_tar_name(name):
    path = PurePosixPath(name)
    return not path.is_absolute() and all(part not in ("..", "") for part in path.parts)


def check_wheel(path):
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
    package = {name for name in names if name.startswith(WHEEL_PREFIX)}
    assert package == {WHEEL_PREFIX + "__init__.py", WHEEL_PREFIX + "college_classifier.py"}, package
    info_dirs = {
        name.split("/", 1)[0]
        for name in names
        if name.startswith("spark_college_classifier-") and ".dist-info/" in name
    }
    assert len(info_dirs) == 1, info_dirs
    info_dir = next(iter(info_dirs))
    metadata = {
        info_dir + "/METADATA",
        info_dir + "/WHEEL",
        info_dir + "/entry_points.txt",
        info_dir + "/top_level.txt",
        info_dir + "/RECORD",
    }
    assert names == package | metadata, names ^ (package | metadata)


def check_and_extract_sdist(path, destination):
    with tarfile.open(path, "r:gz") as archive:
        members = archive.getmembers()
        assert all(safe_tar_name(member.name) for member in members)
        assert all(member.isfile() or member.isdir() for member in members)
        root_parts = {PurePosixPath(member.name).parts[0] for member in members}
        assert len(root_parts) == 1
        root = next(iter(root_parts))
        files = {"/".join(PurePosixPath(member.name).parts[1:]) for member in members if member.isfile()}
        unexpected = {
            name for name in files
            if name not in SDIST_FILES
            and not (
                name.startswith("src/spark_college_classifier.egg-info/")
                and name.removeprefix("src/spark_college_classifier.egg-info/") in EGG_INFO_FILES
            )
        }
        assert not unexpected, unexpected
        assert PACKAGE_FILES <= files, PACKAGE_FILES - files
        for member in members:
            target = destination.joinpath(*PurePosixPath(member.name).parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                source = archive.extractfile(member)
                assert source is not None
                target.write_bytes(source.read())
        return destination / root


def main():
    with tempfile.TemporaryDirectory(prefix="spark-distribution-") as temp:
        tmp = Path(temp)
        env = os.environ.copy()
        env["TMPDIR"] = str(tmp)
        env["PYTHONPYCACHEPREFIX"] = str(tmp / "pycache")
        env["PIP_CACHE_DIR"] = str(tmp / "pip-cache")
        env.pop("PYTHONPATH", None)
        stage = tmp / "stage"
        package = stage / "src" / "spark_portfolio"
        package.mkdir(parents=True)
        for name in ("README.md", "MANIFEST.in", "pyproject.toml"):
            shutil.copy2(ROOT / name, stage / name)
        for name in ("__init__.py", "college_classifier.py"):
            shutil.copy2(ROOT / "src" / "spark_portfolio" / name, package / name)
        synthetic_tests = stage / "tests"
        synthetic_tests.mkdir()
        (synthetic_tests / "test_must_not_be_packaged.py").write_text(
            "# synthetic marker for MANIFEST.in pruning\n", encoding="utf-8"
        )
        dist = tmp / "dist"
        dist.mkdir()
        build_backend(stage, "wheel", dist, env)
        build_backend(stage, "sdist", dist, env)
        wheel = next(dist.glob("*.whl"))
        sdist = next(dist.glob("*.tar.gz"))
        check_wheel(wheel)
        extracted = check_and_extract_sdist(sdist, tmp / "sdist")
        rebuilt = tmp / "rebuilt"
        rebuilt.mkdir()
        build_backend(extracted, "wheel", rebuilt, env)
        rebuilt_wheel = next(rebuilt.glob("*.whl"))
        check_wheel(rebuilt_wheel)

        environment = tmp / "venv"
        venv.EnvBuilder(with_pip=True).create(environment)
        python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        run([str(python), "-m", "pip", "install", "--no-index", "--no-deps", str(wheel)], cwd=tmp, env=env)
        check = (
            "from pathlib import Path; import spark_portfolio; "
            "module_path = Path(spark_portfolio.__file__).resolve(); "
            "environment = Path(" + repr(str(environment)) + ").resolve(); "
            "checkout = Path(" + repr(str(ROOT)) + ").resolve(); "
            "assert environment in module_path.parents, module_path; "
            "assert checkout not in module_path.parents, module_path"
        )
        run([str(python), "-c", check], cwd=tmp, env=env)
        script = environment / ("Scripts/college-classifier.exe" if os.name == "nt" else "bin/college-classifier")
        run([str(script), "--help"], cwd=tmp, env=env)
        invalid = subprocess.run([str(script), "--not-an-option"], cwd=tmp, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert invalid.returncode == 2, invalid.returncode


if __name__ == "__main__":
    main()
