"""Make a Linux package from an explicit runtime file list and deploy to Flex."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def build(dest, files, libs):
    if not libs.exists():
        platforms = ["manylinux_2_28_x86_64","manylinux_2_27_x86_64",
                     "manylinux_2_26_x86_64","manylinux_2_17_x86_64",
                     "manylinux2014_x86_64"]
        args = ["--platform="+p for p in platforms]
        subprocess.run([sys.executable,"-m","pip","install","--isolated",
                        "--target",str(libs),"--python-version","3.14",
                        "--implementation","cp","--only-binary=:all:","--no-compile",
                        "-r",str(ROOT/"requirements.txt"),*args],check=True)
    with ZipFile(dest,"w",ZIP_DEFLATED,compresslevel=4) as archive:
        for name in files:
            f = (ROOT/name).resolve(strict=True)
            if not f.is_relative_to(ROOT) or not f.is_file():
                raise ValueError("Invalid package source")
            archive.write(f,name)
        for f in sorted(libs.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                archive.write(f,".python_packages/lib/site-packages/"+f.relative_to(libs).as_posix())
    print("Package SHA-256", hashlib.sha256(dest.read_bytes()).hexdigest(), flush=True)


def deploy():
    az = shutil.which("az")
    if not az:
        raise SystemExit("Install Azure CLI and select the authorised subscription.")
    env = os.environ
    sub = env["TARGET_SUB"]
    active = subprocess.check_output([az,"account","show","--query","id","-o","tsv"],
                                     text=True).strip()
    if sub != active:
        raise SystemExit("Wrong subscription in Azure CLI.")
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)/"purl.zip"
        libs = Path(env.get("PURL_LINUX_DEPS",Path(tmp)/"deps"))
        build(dest,json.loads(env["SOURCE_FILES"]),libs)
        subprocess.run([az,"functionapp","deployment","source","config-zip",
                        "--subscription",sub,"-g",env["TARGET_RG"],"-n",env["TARGET_NAME"],
                        "--src",str(dest),"--build-remote","false","--timeout","600",
                        "--only-show-errors","-o","none"],check=True)


if __name__ == "__main__":
    deploy()
