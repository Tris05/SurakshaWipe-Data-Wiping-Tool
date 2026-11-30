# ui/verify.py
import os, random, hashlib

def sample_and_hash(devnode: str, sample_count: int = 5, sample_size: int = 4096):
    """
    Read sample_count random blocks (sample_size bytes) from devnode and return list of hex sha256 hashes.
    Requires root privileges to read raw device.
    """
    # open raw device
    hashes = []
    st = os.stat(devnode)
    total = st.st_size if hasattr(st, "st_size") else None
    # better to get size via ioctl in production; here we do a naive approach by reading using os.lseek
    with open(devnode, "rb", buffering=0) as f:
        # determine device size: seek to end if possible
        try:
            f.seek(0, os.SEEK_END)
            total = f.tell()
        except Exception:
            total = None
        if not total or total < sample_size:
            raise RuntimeError("Cannot determine device size or device too small for sampling")
        for i in range(sample_count):
            # pick random offset aligned to sample_size
            max_offset = total - sample_size
            offset = random.randint(0, max_offset // sample_size) * sample_size
            f.seek(offset)
            data = f.read(sample_size)
            h = hashlib.sha256(data).hexdigest()
            hashes.append({"offset": offset, "sha256": h})
    return hashes
