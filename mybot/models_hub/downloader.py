import shutil
import tarfile
import urllib.error
import urllib.request


CHUNK_BYTES = 1 << 20


class DownloadStopped(Exception):

    pass


def download_file(url, target, on_progress=lambda done, total: None, stop=lambda: False):

    partial = target.with_name(target.name + ".part")

    have = partial.stat().st_size if partial.exists() else 0

    request = urllib.request.Request(url, headers={"User-Agent": "My-bot"})

    if have:

        request.add_header("Range", f"bytes={have}-")

    try:

        response = urllib.request.urlopen(request, timeout=60)

    except urllib.error.HTTPError as error:

        if error.code != 416:

            raise

        partial.unlink()

        return download_file(url, target, on_progress, stop)

    with response:

        if response.status != 206:

            have = 0

        length = int(response.headers.get("Content-Length") or 0)

        total = have + length if length else 0

        with partial.open("ab" if have else "wb") as handle:

            while chunk := response.read(CHUNK_BYTES):

                if stop():

                    raise DownloadStopped()

                handle.write(chunk)

                have += len(chunk)

                on_progress(have, total)

    if total and have < total:

        raise OSError(f"Download was cut short: {have} of {total} bytes. Run again to continue.")

    partial.replace(target)


def unpack(archive_path, target):

    staging = target.parent / ".staging"

    shutil.rmtree(staging, ignore_errors=True)

    with tarfile.open(archive_path, "r:bz2") as archive:

        archive.extractall(staging, filter="data")

    (staging / target.name).rename(target)

    shutil.rmtree(staging)

    archive_path.unlink()


def ensure_model(spec, models_dir, on_progress=lambda done, total: None, stop=lambda: False):

    target = models_dir / spec.target

    if target.exists():

        return target

    models_dir.mkdir(parents=True, exist_ok=True)

    if spec.is_archive:

        archive_path = models_dir / f"{spec.target}.tar.bz2"

        if not archive_path.exists():

            download_file(spec.url, archive_path, on_progress, stop)

        try:

            unpack(archive_path, target)

        except (tarfile.TarError, EOFError):

            archive_path.unlink()

            raise

    else:

        download_file(spec.url, target, on_progress, stop)

    return target
