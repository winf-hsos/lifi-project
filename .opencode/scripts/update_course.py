"""Bring this course folder up to date with the latest course version.

Run by the /update-semester command in OpenCode:

    python .opencode/scripts/update_course.py        (on a Mac: python3)

Works for both ways of getting the course folder:

- downloaded as ZIP (the standard way): the newest ZIP is downloaded and
  unpacked over the folder. No Git needed.
- cloned with Git (the alternative): the folder is reset to the newest
  version with Git.

Rules of the course folder, the same for both ways:

- my-code/ belongs to the student. Nothing in it is ever deleted, and the
  student's own files are never changed; files that a template gains later
  are added next to them. Two exceptions: the test files run_test.py and
  compare.py of a challenge belong to the course, so a newer version
  replaces the student's copy; and when a template is rebuilt from scratch
  (Challenge 1 on 3 November 2026), the folder is reset once (RESETS):
  files with the names of the old template are removed, README.md is
  replaced, and files with other names stay.
- Everything else belongs to the course and is read-only for students.
  Changed course files are overwritten, extra files inside course/ are
  removed, and in a Git clone commits made by the student are removed.
- Templates of newly released challenges are copied into my-code/.
- lifi_hardware is installed or updated if the course needs a newer version.

The output is plain text, so the assistant can explain the result.
"""

import hashlib
import io
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MY_CODE = os.path.join(ROOT, "my-code")
TEMPLATES = os.path.join(ROOT, "course", "templates")
NOW = os.path.join(ROOT, "course", "NOW.md")
MODULE_SOURCE = os.path.join(ROOT, "course", "material", "software", "lifi-hardware-source.md")
MODULE_ZIP = "https://github.com/winf-hsos/lifi-hardware/archive/refs/heads/main.zip"
COURSE_ZIP = os.environ.get("LIFI_COURSE_ZIP",
                            "https://github.com/winf-hsos/lifi-project/archive/refs/heads/main.zip")
BRANCH = "main"
# Folders that belong to the course completely; files there that are not part
# of the course are removed. .opencode/ is not in this list because OpenCode
# keeps its own files in it.
COURSE_ONLY = ["course"]
COURSE_ONLY_OPENCODE = [".opencode/commands", ".opencode/procedures", ".opencode/scripts"]


def say(text=""):
    print(text, flush=True)


def stop(problem, advice):
    say(f"PROBLEM: {problem}")
    say(f"WHAT TO DO: {advice}")
    say("Nothing in your folder was changed.")
    sys.exit(1)


def rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def is_student_area(path):
    return path == "my-code" or path.startswith("my-code/")


# --- downloading ---------------------------------------------------------------

def ssl_context():
    """The normal certificates, or pip's own if Python has none (fresh macOS install)."""
    try:
        from pip._vendor import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def system_context():
    """Lets Windows or macOS check the certificate, as the browser does. This
    helps when an antivirus such as ESET reads along on HTTPS and signs the
    connection with a certificate of its own (30 November 2026). pip has
    shipped truststore since version 24.2."""
    try:
        from pip._vendor import truststore
        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:
        return None


def download(url):
    if url.startswith("file:"):
        with urllib.request.urlopen(url) as response:
            return response.read()
    try:
        with urllib.request.urlopen(url, timeout=60, context=ssl.create_default_context()) as r:
            return r.read()
    except (ssl.SSLError, urllib.error.URLError) as error:
        if "CERTIFICATE" not in str(error).upper():
            raise
        failure = error
    # The certificate was rejected: first ask the operating system, then try
    # pip's own certificates (a fresh macOS install has none of its own)
    for context in (system_context(), ssl_context()):
        if context is None:
            continue
        try:
            with urllib.request.urlopen(url, timeout=60, context=context) as r:
                return r.read()
        except (ssl.SSLError, urllib.error.URLError) as error:
            if "CERTIFICATE" not in str(error).upper():
                raise
            failure = error
    raise failure


# --- the ZIP way ---------------------------------------------------------------

def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def update_from_zip():
    """Unpack the newest course ZIP over the folder; returns (changed, removed)."""
    try:
        data = download(COURSE_ZIP)
    except Exception as error:
        stop("The newest course version could not be downloaded.",
             f"Check your internet connection and try again. Details: {error}")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        stop("The downloaded course version is damaged.", "Try again in a few minutes.")

    incoming = {}
    for name in archive.namelist():
        if name.endswith("/"):
            continue
        inner = name.split("/", 1)[1] if "/" in name else name   # drop "lifi-project-main/"
        if inner and (not is_student_area(inner) or inner == "my-code/README.md"):
            incoming[inner] = name

    changed = []
    for inner, name in sorted(incoming.items()):
        target = os.path.join(ROOT, *inner.split("/"))
        content = archive.read(name)
        if os.path.isfile(target):
            with open(target, "rb") as f:
                if f.read() == content:
                    continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as f:
            f.write(content)
        changed.append(inner)

    removed = []
    for area in COURSE_ONLY + COURSE_ONLY_OPENCODE:
        base = os.path.join(ROOT, *area.split("/"))
        for folder, dirs, files in os.walk(base, topdown=False):
            for file in files:
                path = rel(os.path.join(folder, file))
                if path not in incoming:
                    os.remove(os.path.join(folder, file))
                    removed.append(path)
            if folder != base and not os.listdir(folder):
                os.rmdir(folder)
    known_root = {p for p in incoming if "/" not in p}
    stray = [f for f in os.listdir(ROOT)
             if os.path.isfile(os.path.join(ROOT, f)) and f not in known_root
             and not f.startswith(".") and f != "lifi_log.jsonl"]
    return changed, removed, stray


# --- the Git way ---------------------------------------------------------------

def git(*args, check=True):
    result = subprocess.run(["git", "-c", "core.quotePath=false", "-C", ROOT, *args],
                            capture_output=True, text=True, encoding="utf-8",
                            errors="replace")
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed:\n{result.stderr.strip()}")
    return result.stdout.rstrip()


def update_from_git():
    """Reset the clone to the newest version; returns (changed, removed, stray, own_commits)."""
    if shutil.which("git") is None:
        stop("This folder was cloned with Git, but Git cannot be found.",
             "Reinstall Git (see the installation page), then restart OpenCode.")
    fetched = subprocess.run(["git", "-C", ROOT, "fetch", "--quiet", "origin", BRANCH],
                             capture_output=True, text=True, errors="replace")
    if fetched.returncode != 0:
        stop("The newest course version could not be downloaded.",
             "Check your internet connection and try again. Details: "
             + fetched.stderr.strip()[-300:])
    before = git("rev-parse", "HEAD")
    own_commits = git("rev-list", f"origin/{BRANCH}..HEAD", check=False).splitlines()
    touched = [p for p in git("diff", "--name-only", "HEAD").splitlines() if p]
    extra = [p for p in git("ls-files", "--others", "--exclude-standard", "--",
                            *COURSE_ONLY, *COURSE_ONLY_OPENCODE).splitlines() if p]
    changed = git("diff", "--name-only", before, f"origin/{BRANCH}", check=False).splitlines()
    git("reset", "--quiet", "--hard", f"origin/{BRANCH}")
    git("clean", "--quiet", "-f", "-d", "--", *COURSE_ONLY, *COURSE_ONLY_OPENCODE)
    stray = [p for p in git("ls-files", "--others", "--exclude-standard").splitlines()
             if p and not is_student_area(p)]
    return [p for p in changed if p], touched + extra, stray, own_commits


# --- after either way ----------------------------------------------------------

# Files in a template that belong to the course, not to the team: the test
# script and the comparison run unchanged at the acceptance test, so the
# student's copy is always brought up to date with the template.
COURSE_OWNED_FILES = {"run_test.py", "compare.py"}

# One-time resets of a challenge folder, when its template changed so much
# that the old files only get in the way. Since lifi_hardware 0.5.0,
# Challenge 1 is the single file alphabet.py. The reset removes every file
# that carries the name of an earlier template file, replaces README.md with
# the new one, and leaves every other file alone (the team's own files, the
# measurement log). A marker file records that the reset happened, so a file
# the team later names sender.py itself is never touched again.
RESETS = {
    "challenge-1": {
        "id": "2026-11-03 alphabet",
        "remove": ["agreement.py", "sender.py", "receiver.py", "device.py",
                   "run_test.py", "compare.py"],
        "replace": ["README.md"],
    },
}
RESET_MARKER = ".course-reset"


def copy_new_templates(changed_paths):
    """Copy released templates into my-code/; never overwrite the student's work.

    A template folder the student does not have yet is copied whole. If they
    have it, files the template gained later are added, and the course-owned
    test files (COURSE_OWNED_FILES) are replaced when the template has a newer
    version. Every other file they already have stays exactly as it is.
    """
    added, updated, completed, refreshed, retired = [], [], [], [], []
    os.makedirs(MY_CODE, exist_ok=True)
    names = sorted(os.listdir(TEMPLATES)) if os.path.isdir(TEMPLATES) else []
    for name in names:
        source = os.path.join(TEMPLATES, name)
        target = os.path.join(MY_CODE, name)
        if not os.path.isdir(source):
            continue
        if not os.path.exists(target):
            shutil.copytree(source, target,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            added.append(name)
            continue
        new_files = []
        for folder, subfolders, files in os.walk(source):
            subfolders[:] = [d for d in subfolders if d != "__pycache__"]
            for file in files:
                if file.endswith(".pyc"):
                    continue
                src = os.path.join(folder, file)
                dst = os.path.join(target, os.path.relpath(src, source))
                if not os.path.exists(dst):
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                    new_files.append(os.path.relpath(dst, target).replace(os.sep, "/"))
                elif (file in COURSE_OWNED_FILES and folder == source
                      and not same_content(src, dst)):
                    shutil.copy2(src, dst)
                    refreshed.append(f"{name}/{file}")
        was_reset = reset_folder(name, source, target)
        retired += was_reset
        if new_files:
            completed.append((name, sorted(new_files)))
        if not was_reset and any(p.startswith(f"course/templates/{name}/") for p in changed_paths):
            updated.append(name)
    return added, updated, completed, refreshed, retired


def reset_folder(name, source, target):
    """Carry out the one-time reset of RESETS for this folder, if it is due."""
    reset = RESETS.get(name)
    marker = os.path.join(target, RESET_MARKER)
    if not reset:
        return []
    done = []
    if os.path.isfile(marker):
        with open(marker, encoding="utf-8") as f:
            done = [line.strip() for line in f]
    if reset["id"] in done:
        return []
    changed = []
    for file in reset["remove"]:
        old = os.path.join(target, file)
        if os.path.isfile(old) and not os.path.exists(os.path.join(source, file)):
            os.remove(old)
            changed.append(f"{name}/{file}")
    for file in reset["replace"]:
        src, dst = os.path.join(source, file), os.path.join(target, file)
        if os.path.isfile(src) and not (os.path.isfile(dst) and same_content(src, dst)):
            shutil.copy2(src, dst)
            changed.append(f"{name}/{file} (new version)")
    with open(marker, "a", encoding="utf-8") as f:
        f.write(reset["id"] + "\n")
    return changed


def same_content(a, b):
    with open(a, "rb") as fa, open(b, "rb") as fb:
        return fa.read() == fb.read()


def version_tuple(text):
    return tuple(int(x) for x in re.findall(r"\d+", text)[:3])


def update_module():
    """Install lifi_hardware, or update it if the course needs a newer version."""
    needed = None
    try:
        with open(MODULE_SOURCE, encoding="utf-8") as f:
            m = re.search(r"`lifi_hardware` (\d+\.\d+\.\d+)", f.readline())
            needed = m.group(1) if m else None
    except OSError:
        pass
    try:
        from importlib.metadata import version, PackageNotFoundError
        try:
            installed = version("lifi-hardware")
        except PackageNotFoundError:
            installed = None
    except ImportError:
        installed = None

    if installed and needed and version_tuple(installed) >= version_tuple(needed):
        return f"lifi_hardware {installed} is installed, that is the current version."
    what = "Updating" if installed else "Installing"
    say(f"{what} lifi_hardware (this can take a minute) ...")
    result = subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade",
                             "--force-reinstall", "--quiet", MODULE_ZIP],
                            capture_output=True, text=True, errors="replace")
    if result.returncode != 0:
        return ("PROBLEM: lifi_hardware could not be installed. pip said:\n"
                + result.stderr.strip()[-1500:])
    return f"lifi_hardware {needed or ''} installed.".replace("  ", " ")


RERUN = "LIFI_UPDATE_RERUN"


def main():
    script = os.path.abspath(__file__)
    if os.environ.get(RERUN):
        # Second pass with the new version of this script: the folder is
        # already updated, only the steps below still have to run.
        way, changed, reset_note, stray, own_commits = json.loads(os.environ[RERUN])
    else:
        say("Updating your course folder ...")
        before = digest(script)
        own_commits = []
        if os.path.isdir(os.path.join(ROOT, ".git")):
            way = "Git"
            changed, reset, stray, own_commits = update_from_git()
            reset_note = reset
        else:
            way = "ZIP"
            changed, removed, stray = update_from_zip()
            reset_note = removed
        if digest(script) != before:
            # The update brought a new version of this very script. Python
            # still runs the old one, so hand over to the new one once; it
            # knows what the course needs now (removed test files, say).
            env = dict(os.environ)
            env[RERUN] = json.dumps([way, changed, reset_note, stray, own_commits])
            sys.exit(subprocess.run([sys.executable, script], env=env).returncode)

    added, updated, completed, refreshed, retired = copy_new_templates(changed)
    module = update_module()

    say()
    say(f"RESULT (course folder from {way})")
    if changed:
        say(f"- New course material: {len(changed)} course file(s) added or changed.")
    else:
        say("- There was no new course material; your course folder is up to date.")
    if own_commits:
        say(f"- NOT ALLOWED: {len(own_commits)} Git commit(s) had been made in this folder. "
            "They were removed. Students do not commit here; your work lives in my-code/.")
    if reset_note:
        say(f"- {len(reset_note)} file(s) outside my-code/ had been changed or added and were "
            "reset. Course files are read-only; put your own files in my-code/.")
    if stray:
        say(f"- These files of yours are outside my-code/: {', '.join(stray)}. "
            "They were left alone, but please move them into my-code/.")
    for name in added:
        say(f"- NEW: my-code/{name}/ is ready for you to work in.")
    for name, files in completed:
        say(f"- NEW FILES in my-code/{name}/: {', '.join(files)}. "
            f"Your own files there were not changed.")
    if refreshed:
        say(f"- UPDATED test files: my-code/{', my-code/'.join(refreshed)}. These belong to the "
            "course and run unchanged at the acceptance test, so they always follow the template.")
    if retired:
        say(f"- RESET to the new template: my-code/{', my-code/'.join(retired)}. These old template "
            "files were removed or replaced once, because the challenge now works differently "
            "(Challenge 1: everything in alphabet.py). Files with other names, your own, were kept.")
    for name in updated:
        say(f"- The template course/templates/{name}/ was improved. Your own files in my-code/{name}/ "
            f"were NOT changed; your assistant can bring the improvement into your copy if you agree.")
    say(f"- {module}")
    if os.path.isfile(NOW):
        with open(NOW, encoding="utf-8") as f:
            for line in f:
                if line.startswith("Updated:"):
                    say(f"- course/NOW.md: {line.strip()}")
                    break


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        say(f"PROBLEM: {error}")
        say("WHAT TO DO: Show this message to your assistant or to Nicolas.")
        sys.exit(1)
