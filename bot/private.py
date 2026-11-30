import os
import time
from zipfile import ZipFile, ZIP_STORED
from shutil import rmtree
from pyrogram import Client, filters, types
from utils import zip_work, dir_work, up_progress, Msg, db_session, User, commit

ACTIVE_DOWNLOADS = {}


@Client.on_message(filters.command("start"))
async def start(_, msg: types.Message):
    uid = msg.from_user.id
    with db_session:
        if not User.get(uid=uid):
            User(uid=uid, status=0)
            commit()
    await msg.reply(Msg.start(msg))


@Client.on_message(filters.command("zip"))
async def start_zip(_, msg: types.Message):
    uid = msg.from_user.id
    await msg.reply(Msg.zip)

    with db_session:
        usr = User.get(uid=uid)
        if not usr:
            User(uid=uid, status=1)
        else:
            usr.status = 1
        commit()

    work_dir = dir_work(uid)
    if os.path.exists(work_dir):
        rmtree(work_dir)
    os.makedirs(work_dir, exist_ok=True)
    ACTIVE_DOWNLOADS[uid] = 0


@Client.on_message(filters.media)
async def enter_files(_, msg: types.Message):
    uid = msg.from_user.id

    with db_session:
        usr = User.get(uid=uid)
        if not usr or usr.status != 1:
            await msg.reply(Msg.send_zip)
            return

    media = msg.document or msg.video or msg.photo or msg.audio
    file_size = getattr(media, "file_size", 0)
    if file_size > 2097152000:
        await msg.reply(Msg.too_big)
        return

    work_dir = dir_work(uid)
    os.makedirs(work_dir, exist_ok=True)

    ACTIVE_DOWNLOADS[uid] = ACTIVE_DOWNLOADS.get(uid, 0) + 1
    file_name = getattr(media, "file_name", None) or f"{media.file_unique_id}.mp4"
    save_path = os.path.join(work_dir, file_name)
    downsts = await msg.reply(f"⬇️ Downloading `{file_name}` (0%)...", quote=True)

    last_update = [0.0]

    async def down_progress(current, total):
        now = time.time()
        if now - last_update[0] >= 5 or current == total:
            last_update[0] = now
            pct = (current * 100 / total) if total else 0
            try:
                await downsts.edit_text(f"⬇️ `{file_name}`: **{pct:.1f}%**")
            except Exception:
                pass

    try:
        await msg.download(file_name=save_path, progress=down_progress)
        await downsts.edit_text(f"✅ Downloaded: `{file_name}`")
    except Exception as e:
        await downsts.edit_text(f"❌ Failed: {e}")
    finally:
        ACTIVE_DOWNLOADS[uid] = max(0, ACTIVE_DOWNLOADS.get(uid, 1) - 1)


@Client.on_message(filters.command("stopzip"))
async def stop_zip(_, msg: types.Message):
    uid = msg.from_user.id

    if ACTIVE_DOWNLOADS.get(uid, 0) > 0:
        await msg.reply(f"⏳ Ekhono {ACTIVE_DOWNLOADS[uid]}ti file download hochhe! Sob `✅ Downloaded` hole tarpor `/stopzip` dao.")
        return

    if len(msg.command) == 1:
        zip_path = zip_work(uid)
    else:
        custom_name = " ".join(msg.command[1:])
        if not custom_name.endswith(".zip"):
            custom_name += ".zip"
        zip_path = os.path.join("static", custom_name)

    with db_session:
        usr = User.get(uid=uid)
        if usr and usr.status == 1:
            usr.status = 0
            commit()
        else:
            await msg.reply(Msg.send_zip)
            return

    work_dir = dir_work(uid)
    files = os.listdir(work_dir) if os.path.exists(work_dir) else []

    if not files:
        await msg.reply(Msg.zero_files)
        if os.path.exists(work_dir):
            rmtree(work_dir)
        return

    stsmsg = await msg.reply(Msg.zipping.format(len(files)))

    with ZipFile(zip_path, "w", compression=ZIP_STORED) as zf:
        for file in files:
            file_path = os.path.join(work_dir, file)
            if os.path.isfile(file_path):
                zf.write(file_path, arcname=file)

    await stsmsg.edit_text(Msg.uploading)

    try:
        await msg.reply_document(zip_path, progress=up_progress, progress_args=(stsmsg,))
    except Exception as e:
        await msg.reply(Msg.unknow_error.format(str(e)))
    finally:
        await stsmsg.delete()
        if os.path.exists(zip_path):
            os.remove(zip_path)
        if os.path.exists(work_dir):
            rmtree(work_dir)
