from pyrogram import Client, filters, types
from zipfile import ZipFile
from os import remove, rmdir, mkdir
from utils import zip_work, dir_work, up_progress, list_dir, Msg, db_session, User, commit


@Client.on_message(filters.command("start"))
def start(_, msg: types.Message):
    """ reply start message and add the user to database """
    uid = msg.from_user.id

    with db_session:
        if not User.get(uid=uid):
            User(uid=uid, status=0)
            commit()

    msg.reply(Msg.start(msg))


@Client.on_message(filters.command("zip"))
def start_zip(_, msg: types.Message):
    """ starting get files to archive """
    uid = msg.from_user.id

    msg.reply(Msg.zip)

    with db_session:
        usr = User.get(uid=uid)
        if not usr:
            usr = User(uid=uid, status=1)
        else:
            usr.status = 1
        commit()

    try:
        mkdir(dir_work(uid))
    except FileExistsError:
        for file in list_dir(uid):
            remove(dir_work(uid) + file)
        rmdir(dir_work(uid))
        mkdir(dir_work(uid))


@Client.on_message(filters.media)
def enter_files(_, msg: types.Message):
    """ download files """
    uid = msg.from_user.id

    with db_session:
        usr = User.get(uid=uid)
        if usr and usr.status == 1:
            media = msg.document or msg.video or msg.photo or msg.audio

            if getattr(media, "file_size", 0) > 2097152000:
                msg.reply(Msg.too_big)
            elif len(list_dir(uid)) > 500:
                msg.reply(Msg.too_much)
            else:
                downsts = msg.reply(Msg.downloading, quote=True)
                msg.download(dir_work(uid))
                downsts.delete()
        else:
            msg.reply(Msg.send_zip)


@Client.on_message(filters.command("stopzip"))
def stop_zip(_, msg: types.Message):
    """ exit from insert mode and send the archive """
    uid = msg.from_user.id

    if len(msg.command) == 1:
        zip_path = zip_work(uid)
    else:
        custom_name = " ".join(msg.command[1:])
        if not custom_name.endswith(".zip"):
            custom_name += ".zip"
        zip_path = "static/" + custom_name

    with db_session:
        usr = User.get(uid=uid)
        if usr and usr.status == 1:
            usr.status = 0
            commit()
        else:
            msg.reply(Msg.send_zip)
            return

    files = list_dir(uid)
    stsmsg = msg.reply(Msg.zipping.format(len(files)))

    if not files:
        msg.reply(Msg.zero_files)
        rmdir(dir_work(uid))
        return

    with ZipFile(zip_path, "w") as zf:
        for file in files:
            file_path = f"{dir_work(uid)}{file}"
            zf.write(file_path, arcname=file)
            remove(file_path)

    stsmsg.edit_text(Msg.uploading)

    try:
        msg.reply_document(zip_path, progress=up_progress, progress_args=(stsmsg,))
    except Exception as e:
        msg.reply(Msg.unknow_error.format(str(e)))

    stsmsg.delete()
    remove(zip_path)
    rmdir(dir_work(uid))
