"""Owner-only ZIP-to-GitHub uploader using Git Data API, not local git."""
import asyncio
import base64
import os
import re
import stat
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath

from github import Auth, Github, GithubException, InputGitAuthor, InputGitTreeElement
from pyrogram import filters

from config import OWNER_ID
from IstkharMusic import app

_CONFIG = {}
_UPLOAD_LOCK = asyncio.Lock()
_CONFIG_TTL = 300
_MAX_ZIP = 50 * 1024 * 1024
_MAX_TOTAL = 100 * 1024 * 1024
_MAX_FILE = 25 * 1024 * 1024
_MAX_FILES = 3500
_SKIP_DIRS = {".git", "__MACOSX", "__pycache__", ".venv", "venv", "node_modules"}
_SKIP_NAMES = {".DS_Store", ".env", "credentials.json", "secrets.json", "id_rsa", "id_ed25519"}
_SECRET = re.compile(rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{35,}|\b[0-9]{7,13}:[A-Za-z0-9_-]{30,}\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|mongodb(?:\+srv)?://[^/\s:@]+:[^@\s]+@)")
_REPO_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
_BRANCH = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,127}$")


def _valid_target(name, branch):
    if not _REPO_NAME.fullmatch(name) or name in {".", "..", ".git"}:
        raise ValueError("Invalid repository name.")
    if not _BRANCH.fullmatch(branch) or any(x in branch for x in ("..", "//", "@{")) or branch.endswith(("/", ".", ".lock")) or any(x.startswith(".") or x.endswith(".lock") for x in branch.split("/")):
        raise ValueError("Invalid branch name.")


def _sensitive(parts):
    return any(p.lower() in {x.lower() for x in _SKIP_DIRS} for p in parts[:-1]) or parts[-1].lower() in {x.lower() for x in _SKIP_NAMES} or parts[-1].lower().startswith(".env.") and parts[-1].lower() not in (".env.example", ".env.sample", ".env.template") or parts[-1].lower().endswith((".session", ".session-journal", ".pem", ".key", ".pyc"))


def _extract_zip(archive, target):
    """Extract only safe ordinary files; reject dangerous or oversized archives."""
    seen = set()
    total = 0
    count = 0
    skipped = 0
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        if len(infos) > _MAX_FILES * 2:
            raise ValueError("Too many archive members.")
        for entry in infos:
            name = entry.filename.replace("\\", "/")
            p = PurePosixPath(name)
            parts = p.parts
            if not parts or p.is_absolute() or ".." in parts or ":" in parts[0] or "\x00" in name:
                raise ValueError("Unsafe ZIP path.")
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError("ZIP contains a symbolic link.")
            if entry.is_dir():
                continue
            if _sensitive(parts):
                skipped += 1
                continue
            if entry.flag_bits & 1:
                raise ValueError("Encrypted ZIP is unsupported.")
            count += 1
            total += entry.file_size
            if count > _MAX_FILES or entry.file_size > _MAX_FILE or total > _MAX_TOTAL:
                raise ValueError("ZIP exceeds upload limits.")
            rel = p.as_posix()
            if rel in seen:
                raise ValueError("Duplicate path in ZIP.")
            seen.add(rel)
            out = target.joinpath(*parts)
            out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(entry) as source, out.open("xb") as dest:
                data = source.read(_MAX_FILE + 1)
                if len(data) > _MAX_FILE:
                    raise ValueError("File exceeds upload limit.")
                if _SECRET.search(data):
                    raise ValueError("Potential credential detected in a file. Remove credentials and upload again.")
                dest.write(data)
    if not count:
        raise ValueError("ZIP contains no uploadable files.")
    children = list(target.iterdir())
    return (children[0] if len(children) == 1 and children[0].is_dir() else target), skipped


def _head(repo, branch, attempts=1):
    for attempt in range(attempts):
        try:
            return repo.get_git_commit(repo.get_branch(branch).commit.sha)
        except GithubException as exc:
            if exc.status not in (404, 409):
                raise
            if attempt + 1 < attempts:
                time.sleep(1)
    return None


def _upload(token, author_name, email, repo_name, private, branch, root):
    _valid_target(repo_name, branch)
    # A token belonging to the owner is used only for this explicit request.
    g = Github(auth=Auth.Token(token), timeout=30)
    try:
        account = g.get_user()
        try:
            repo = account.get_repo(repo_name)
            created = False
        except GithubException as exc:
            if exc.status != 404:
                raise
            repo = account.create_repo(repo_name, private=private, auto_init=True,
                                       description="Source code uploaded by bot")
            created = True
        if bool(repo.private) != private:
            raise ValueError("Existing repository visibility differs. Use its current visibility.")
        default = repo.default_branch
        head = _head(repo, branch, 6 if created else 1)
        base = head or _head(repo, default, 6 if created else 1)
        if base is None:
            repo.create_file("README.md", "Initialize repository", "# " + repo_name, branch=default)
            base = _head(repo, default, 6)
            if branch == default:
                head = base
        if base is None:
            raise RuntimeError("Repository initialization did not finish.")
        # Preserve files not in this ZIP and never force-push existing history.
        tree = base.tree
        chunk = []
        chunk_bytes = 0
        count = 0
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            data = path.read_bytes()
            mode = "100755" if path.suffix == ".sh" or path.name in ("start", "setup") else "100644"
            blob = repo.create_git_blob(base64.b64encode(data).decode("ascii"), "base64")
            chunk.append(InputGitTreeElement(rel, mode, "blob", sha=blob.sha))
            chunk_bytes += len(data)
            count += 1
            if len(chunk) >= 80 or chunk_bytes >= 2 * 1024 * 1024:
                tree = repo.create_git_tree(chunk, base_tree=tree)
                chunk, chunk_bytes = [], 0
        if chunk:
            tree = repo.create_git_tree(chunk, base_tree=tree)
        author = InputGitAuthor(author_name, email)
        commit = repo.create_git_commit("Upload via bot", tree, [base], author=author, committer=author)
        if head:
            repo.get_git_ref("heads/" + branch).edit(commit.sha, force=False)
        else:
            repo.create_git_ref("refs/heads/" + branch, commit.sha)
            if created and branch != default:
                repo.edit(default_branch=branch)
        return repo.html_url, repo.private, count
    finally:
        g.close()


def _read_config():
    if _CONFIG and time.monotonic() - _CONFIG["timestamp"] <= _CONFIG_TTL:
        return dict(_CONFIG)
    _CONFIG.clear()
    token = os.getenv("GITHUB_UPLOAD_TOKEN", "").strip()
    name = os.getenv("GITHUB_UPLOAD_NAME", "").strip()
    email = os.getenv("GITHUB_UPLOAD_EMAIL", "").strip()
    return dict(token=token, name=name, email=email) if token and name and email else None


async def _expire(timestamp):
    await asyncio.sleep(_CONFIG_TTL)
    if _CONFIG.get("timestamp") == timestamp:
        _CONFIG.clear()


@app.on_message(filters.command("gitconfig") & filters.user(OWNER_ID) & filters.private & ~filters.forwarded)
async def gitconfig(client, message):
    if not message.from_user or message.from_user.id != OWNER_ID:
        return
    parts = message.command
    if len(parts) != 4 or "@" not in parts[2]:
        return await message.reply_text("» <b>υsᴧɢє :</b> <code>/gitconfig username email token</code>\nᴘʀɪᴠᴧᴛє ᴄʜᴧᴛ σηʟʏ.")
    name, email, token = parts[1:]
    timestamp = time.monotonic()
    _CONFIG.update(name=name, email=email, token=token, timestamp=timestamp)
    asyncio.create_task(_expire(timestamp))
    try:
        await message.delete()
    except Exception:
        pass
    await client.send_message(message.chat.id, "<blockquote>✅ <b>ɢɪᴛʜυʙ ᴄσηғɪɢ sєᴛ.</b>\nᴠᴧʟɪᴅ ғσʀ 5 ϻɪηυᴛєs.</blockquote>")


@app.on_message(filters.command(["gitupload", "gt"]) & filters.user(OWNER_ID) & filters.private & ~filters.forwarded)
async def gitupload(client, message):
    if not message.from_user or message.from_user.id != OWNER_ID:
        return
    if len(message.command) < 2 or len(message.command) > 4:
        return await message.reply_text("» <b>υsᴧɢє :</b> <code>/gitupload repo_name private/public branch_name</code>\nʀєᴘʟʏ ᴛσ ᴧ ᴢɪᴘ ғɪʟє.")
    config = _read_config()
    if not config:
        return await message.reply_text("<blockquote>⚠️ ᴄσηғɪɢ єxᴘɪʀєᴅ. υsє /gitconfig.</blockquote>")
    repo_name = message.command[1]
    visibility = message.command[2].lower() if len(message.command) >= 3 else "private"
    branch = message.command[3] if len(message.command) >= 4 else "main"
    if visibility not in ("public", "private"):
        return await message.reply_text("⚠️ υsє <code>private</code> σʀ <code>public</code>.")
    try:
        _valid_target(repo_name, branch)
    except ValueError:
        return await message.reply_text("⚠️ ɪηᴠᴧʟɪᴅ ʀєᴘσ σʀ ʙʀᴧηᴄʜ.")
    replied = message.reply_to_message
    if not (replied and replied.document and (replied.document.file_name or "").lower().endswith(".zip")):
        return await message.reply_text("⚠️ ʀєᴘʟʏ ᴛσ ᴧ ᴢɪᴘ ғɪʟє.")
    if replied.document.file_size and replied.document.file_size > _MAX_ZIP:
        return await message.reply_text("⚠️ ᴢɪᴘ ʟɪϻɪᴛ : 50 MB.")
    if _UPLOAD_LOCK.locked():
        return await message.reply_text("⚠️ υᴘʟσᴧᴅ ᴧʟʀєᴧᴅʏ ʀυηηɪηɢ.")
    async with _UPLOAD_LOCK:
        status = await message.reply_text("<blockquote>⏳ <b>ᴘʀσᴄєssɪηɢ ʏσυʀ ᴢɪᴘ...</b></blockquote>")
        try:
            with tempfile.TemporaryDirectory(prefix="github_upload_") as directory:
                base = Path(directory)
                archive = base / "upload.zip"
                root = base / "source"
                root.mkdir()
                await replied.download(file_name=str(archive))
                if archive.stat().st_size > _MAX_ZIP:
                    raise ValueError("ZIP exceeds 50 MB.")
                unpacked, skipped = await asyncio.to_thread(_extract_zip, archive, root)
                url, private, count = await asyncio.to_thread(
                    _upload, config["token"], config["name"], config["email"],
                    repo_name, visibility == "private", branch, unpacked)
            await status.edit_text(
                "<blockquote>✅ <b>ʀєᴘσ υᴘʟσᴧᴅєᴅ</b>\n"
                f"◎ ᴠɪsɪʙɪʟɪᴛʏ : {'Private' if private else 'Public'}\n"
                f"◎ ʙʀᴧηᴄʜ : <code>{branch}</code>\n"
                f"◎ ғɪʟєs : <code>{count}</code>\n"
                f"◎ sᴋɪᴘᴘєᴅ : <code>{skipped}</code>\n"
                f"◎ <a href=\"{url}\">ɢɪᴛʜυʙ ʀєᴘσ</a></blockquote>"
            )
        except GithubException as exc:
            # Never echo raw API errors or credentials.
            await status.edit_text(f"❌ ɢɪᴛʜυʙ ᴧᴘɪ єʀʀσʀ : <code>{exc.status}</code>. ᴄʜєᴄᴋ ᴛσᴋєη, ᴘєʀϻɪssɪσηs ᴧηᴅ ʙʀᴧηᴄʜ.")
        except ValueError as exc:
            from html import escape
            await status.edit_text("❌ " + escape(str(exc)))
        except (zipfile.BadZipFile, OSError):
            await status.edit_text("❌ ᴢɪᴘ ʀєᴧᴅ / єxᴛʀᴧᴄᴛ ғᴧɪʟєᴅ.")
        except Exception:
            await status.edit_text("❌ υᴘʟσᴧᴅ ғᴧɪʟєᴅ. ᴄʜєᴄᴋ ʀєᴘσ ᴧηᴅ ᴛσᴋєη ᴘєʀϻɪssɪσηs.")
