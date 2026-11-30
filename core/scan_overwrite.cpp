// core/scan_overwrite.cpp
#include <dirent.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <linux/fs.h>     // BLKGETSIZE64
#include <sys/stat.h>
#include <sys/types.h>
#include <string>
#include <vector>
#include <fstream>
#include <cstring>
#include <iostream>
#include <functional>
#include <memory>
#include <sstream>
#include <cstdlib>

struct DeviceInfo {
    std::string devnode;
    std::string name;
    std::string model;
    std::string serial;
    uint64_t size_bytes;
    bool is_ssd;
};

static std::string read_one_line(const std::string &path) {
    std::ifstream f(path);
    if (!f.is_open()) return "";
    std::string s; std::getline(f, s);
    return s;
}

static uint64_t get_blk_size(const std::string &devnode) {
    int fd = open(devnode.c_str(), O_RDONLY | O_CLOEXEC);
    if (fd < 0) return 0;
    uint64_t size = 0;
    if (ioctl(fd, BLKGETSIZE64, &size) != 0) { close(fd); return 0; }
    close(fd);
    return size;
}

std::vector<DeviceInfo> scan_devices() {
    std::vector<DeviceInfo> out;
    DIR *d = opendir("/sys/block");
    if (!d) return out;
    struct dirent *entry;
    while ((entry = readdir(d)) != nullptr) {
        std::string name(entry->d_name);
        if (name == "." || name == "..") continue;
        if (name.rfind("loop",0) == 0 || name.rfind("ram",0) == 0) continue;
        DeviceInfo di;
        di.name = name;
        di.devnode = "/dev/" + name;
        di.size_bytes = get_blk_size(di.devnode);
        di.model = read_one_line("/sys/block/" + name + "/device/model");
        di.serial = read_one_line("/sys/block/" + name + "/device/serial");
        std::string rot = read_one_line("/sys/block/" + name + "/queue/rotational");
        di.is_ssd = (rot == "0");
        out.push_back(di);
    }
    closedir(d);
    return out;
}

bool overwrite_device(const std::string &devnode, uint64_t total_bytes,
                      size_t chunk_size, std::function<void(int)> progress_cb) {
    int fd = open(devnode.c_str(), O_WRONLY | O_DIRECT | O_SYNC);
    if (fd < 0) {
        fd = open(devnode.c_str(), O_WRONLY | O_SYNC);
        if (fd < 0) return false;
    }

    void *buf = nullptr;
    size_t align = 4096;
    if (posix_memalign(&buf, align, chunk_size) != 0) {
        close(fd); return false;
    }
    memset(buf, 0x00, chunk_size);

    uint64_t written = 0;
    while (written < total_bytes) {
        size_t to_write = (size_t)std::min<uint64_t>(chunk_size, total_bytes - written);
        ssize_t w = write(fd, buf, to_write);
        if (w <= 0) { free(buf); close(fd); return false; }
        written += (size_t)w;
        if (progress_cb) {
            int percent = (int)((written * 100) / total_bytes);
            progress_cb(percent);
        }
    }
    fsync(fd);
    free(buf);
    close(fd);
    return true;
}

static int run_cmd(const std::string &cmd, std::string &stdout_out) {
    FILE *p = popen(cmd.c_str(), "r");
    if (!p) return -1;
    char buf[512];
    std::ostringstream ss;
    while (fgets(buf, sizeof(buf), p)) ss << buf;
    int rc = pclose(p);
    stdout_out = ss.str();
    return rc;
}

bool ata_secure_erase_via_hdparm(const std::string &devnode, std::function<void(int)> progress_cb) {
    std::string out;
    // set a temporary password and run secure erase (hdparm will prompt or may block)
    std::string cmd = "echo -n 'P@ssw0rd' | sudo hdparm --user-master u --security-set-pass P@ssw0rd " + devnode + " 2>&1";
    run_cmd(cmd, out);
    cmd = "sudo hdparm --user-master u --security-erase P@ssw0rd " + devnode + " 2>&1";
    run_cmd(cmd, out);
    if (progress_cb) progress_cb(100);
    return true;
}

bool nvme_sanitize_via_cli(const std::string &devnode, std::function<void(int)> progress_cb) {
    std::string out;
    std::string cmd = "sudo nvme sanitize " + devnode + " --action 1";
    run_cmd(cmd, out);
    if (progress_cb) progress_cb(100);
    return true;
}

std::string hpa_dco_identify(const std::string &devnode) {
    std::string out;
    run_cmd("sudo hdparm --dco-identify " + devnode + " 2>&1", out);
    return out;
}
