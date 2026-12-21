# -*- coding: utf-8 -*-
"""Remote SFTP storage for the CMaNGOS Classic 1.12 Spell.dbc editor.

The editor keeps its working DBC directory local (so the existing editors,
MPQ packer and rollback paths stay unchanged).  This module explicitly pulls
the server's *.dbc files into that local directory and pushes the two files
this tool edits back to the server with a timestamped remote backup and an
atomic rename.
"""
import hashlib
import os
import shutil
import stat
import time


class SftpSyncError(RuntimeError):
    pass


DEFAULT_PUSH_FILES = ("Spell.dbc", "SkillLineAbility.dbc")


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _connect(host, port, user, password, timeout=15):
    """Open an SSH+SFTP session.  Password stays in memory and is never logged."""
    try:
        import paramiko
    except Exception as exc:  # pragma: no cover - depends on local install
        raise SftpSyncError("未安装 paramiko，无法使用 SFTP：%s" % exc)
    if not str(host or "").strip():
        raise SftpSyncError("SFTP 主机不能为空")
    if not str(user or "").strip():
        raise SftpSyncError("SFTP 用户不能为空")
    try:
        port = int(port)
    except Exception:
        raise SftpSyncError("SFTP 端口必须是整数")
    if not (1 <= port <= 65535):
        raise SftpSyncError("SFTP 端口必须在 1-65535")

    client = paramiko.SSHClient()
    try:
        client.load_system_host_keys()
    except Exception:
        pass
    # The original tool uses a plain password on a LAN Termux server.  Keep
    # first-use acceptance for convenience; callers can pre-populate known_hosts.
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            hostname=str(host).strip(), port=port, username=str(user).strip(),
            password=password or "", timeout=timeout, banner_timeout=timeout,
            auth_timeout=timeout, allow_agent=False, look_for_keys=False,
        )
        sftp = client.open_sftp()
        return client, sftp
    except Exception as exc:
        client.close()
        raise SftpSyncError("SFTP 连接失败 %s@%s:%s：%s" % (user, host, port, exc))


def _remote_dir(sftp, remote_dir):
    d = str(remote_dir or "").strip()
    if not d:
        raise SftpSyncError("远程 DBC 目录不能为空")
    try:
        st = sftp.stat(d)
    except Exception as exc:
        raise SftpSyncError("远程目录不存在或不可访问：%s（%s）" % (d, exc))
    if not stat.S_ISDIR(st.st_mode or 0):
        raise SftpSyncError("远程路径不是目录：%s" % d)
    return d.rstrip("/") or "/"


def test_connection(host, port, user, password, remote_dir, timeout=15):
    client, sftp = _connect(host, port, user, password, timeout)
    try:
        d = _remote_dir(sftp, remote_dir)
        files = [a for a in sftp.listdir_attr(d)
                 if stat.S_ISREG(a.st_mode or 0) and a.filename.lower().endswith(".dbc")]
        names = sorted(a.filename for a in files)
        return {
            "remote_dir": d, "count": len(names), "bytes": sum(int(a.st_size or 0) for a in files),
            "has_spell": "Spell.dbc" in names,
            "has_skill_line_ability": "SkillLineAbility.dbc" in names,
            "names": names,
        }
    except SftpSyncError:
        raise
    except Exception as exc:
        raise SftpSyncError("读取远程目录失败：%s" % exc)
    finally:
        try:
            sftp.close()
        except Exception:
            pass
        client.close()


def pull_dbc(host, port, user, password, remote_dir, local_dir,
             backup_dir=None, timeout=15, progress=None):
    """Download all remote *.dbc into local_dir.

    Unchanged files (same SHA-256) are left alone.  Before replacing a changed
    local file, the old copy is put under backup_dir/sftp_pull_<timestamp>/.
    """
    if not local_dir:
        raise SftpSyncError("本地 DBC 目录不能为空")
    os.makedirs(local_dir, exist_ok=True)
    client, sftp = _connect(host, port, user, password, timeout)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    backup_subdir = os.path.join(backup_dir, "sftp_pull_" + stamp) if backup_dir else None
    downloaded = unchanged = 0
    total_bytes = 0
    names = []
    backed = []
    try:
        d = _remote_dir(sftp, remote_dir)
        attrs = sorted((a for a in sftp.listdir_attr(d)
                        if stat.S_ISREG(a.st_mode or 0) and a.filename.lower().endswith(".dbc")),
                       key=lambda a: a.filename.lower())
        if not attrs:
            raise SftpSyncError("远程目录没有 .dbc 文件：%s" % d)
        for a in attrs:
            name = a.filename
            if os.path.basename(name) != name:
                continue
            remote = d + "/" + name
            local = os.path.join(local_dir, name)
            tmp = local + ".sftp_downloading"
            if progress:
                progress("下载 %s" % name)
            try:
                sftp.get(remote, tmp)
                size = os.path.getsize(tmp)
                if a.st_size is not None and size != int(a.st_size):
                    raise SftpSyncError("下载大小不符：%s (%d != %d)" % (name, size, int(a.st_size)))
                if os.path.isfile(local) and _sha256_file(local) == _sha256_file(tmp):
                    os.remove(tmp)
                    unchanged += 1
                    names.append(name)
                    continue
                if os.path.isfile(local) and backup_subdir:
                    os.makedirs(backup_subdir, exist_ok=True)
                    bdst = os.path.join(backup_subdir, name)
                    shutil.copy2(local, bdst)
                    backed.append(bdst)
                os.replace(tmp, local)
                downloaded += 1
                total_bytes += size
                names.append(name)
            finally:
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
        return {
            "remote_dir": d, "local_dir": os.path.abspath(local_dir),
            "total": len(names), "downloaded": downloaded, "unchanged": unchanged,
            "bytes": total_bytes, "names": names, "backup_dir": backup_subdir,
            "backed_up": backed,
        }
    except SftpSyncError:
        raise
    except Exception as exc:
        raise SftpSyncError("从 SFTP 拉取 DBC 失败：%s" % exc)
    finally:
        try:
            sftp.close()
        except Exception:
            pass
        client.close()


def push_dbc(host, port, user, password, remote_dir, local_dir,
             names=DEFAULT_PUSH_FILES, backup_remote=True, timeout=15, progress=None):
    """Upload edited DBC files with remote backups and atomic rename.

    Only files named in ``names`` that exist locally are uploaded.  The remote
    copy is never overwritten without a timestamped ``.bak`` first when
    backup_remote is true.
    """
    if not local_dir:
        raise SftpSyncError("本地 DBC 目录不能为空")
    client, sftp = _connect(host, port, user, password, timeout)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    uploaded = []
    try:
        d = _remote_dir(sftp, remote_dir)
        for name in names:
            if os.path.basename(name) != name:
                raise SftpSyncError("非法文件名：%s" % name)
            local = os.path.join(local_dir, name)
            if not os.path.isfile(local):
                continue
            remote = d + "/" + name
            if progress:
                progress("上传 %s" % name)
            backup_name = None
            if backup_remote:
                try:
                    with sftp.open(remote, "rb") as rf:
                        old = rf.read()
                    backup_name = name + ".bak." + stamp
                    with sftp.open(d + "/" + backup_name, "wb") as bf:
                        bf.write(old)
                except IOError:
                    backup_name = None  # first upload: nothing to back up
            tmp = remote + ".uploading"
            try:
                sftp.put(local, tmp, confirm=True)
                try:
                    sftp.posix_rename(tmp, remote)
                except Exception:
                    # Fallback for servers without the posix-rename extension.
                    try:
                        sftp.remove(remote)
                    except IOError:
                        pass
                    sftp.rename(tmp, remote)
            finally:
                try:
                    sftp.remove(tmp)
                except Exception:
                    pass
            uploaded.append({
                "name": name, "local": local, "remote": remote,
                "size": os.path.getsize(local), "sha256": _sha256_file(local),
                "backup": backup_name,
            })
        if not uploaded:
            raise SftpSyncError("本地 DBC 目录里没有可上传的 Spell.dbc / SkillLineAbility.dbc")
        return {"remote_dir": d, "uploaded": uploaded}
    except SftpSyncError:
        raise
    except Exception as exc:
        raise SftpSyncError("上传 DBC 到 SFTP 失败：%s" % exc)
    finally:
        try:
            sftp.close()
        except Exception:
            pass
        client.close()
