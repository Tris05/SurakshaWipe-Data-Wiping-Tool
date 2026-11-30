// core/pybind_module.cpp
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "scan_overwrite.cpp"
namespace py = pybind11;

PYBIND11_MODULE(secure_wipe_core, m) {
    m.doc() = "Secure wipe core (scan + overwrite + wrappers)";

    m.def("scan_devices", [](){
        auto vec = scan_devices();
        py::list out;
        for (const auto &d : vec) {
            py::dict dd;
            dd["devnode"] = d.devnode;
            dd["name"] = d.name;
            dd["model"] = d.model;
            dd["serial"] = d.serial;
            dd["size_bytes"] = (unsigned long long)d.size_bytes;
            dd["is_ssd"] = d.is_ssd;
            out.append(dd);
        }
        return out;
    });

    m.def("start_overwrite", [](const std::string &devnode, size_t chunk_kib, py::function pycb) {
        auto cb = [pycb](int p){
            py::gil_scoped_acquire acquire;
            try { pycb(p); } catch(...) {}
        };
        uint64_t total = get_blk_size(devnode);
        size_t chunk = chunk_kib * 1024;
        bool ok = overwrite_device(devnode, total, chunk, cb);
        return ok ? 0 : -1;
    }, py::arg("devnode"), py::arg("chunk_kib")=4096, py::arg("progress_cb"));

    m.def("ata_secure_erase_hdparm", [](const std::string &devnode, py::function pycb){
        auto cb = [pycb](int p){ py::gil_scoped_acquire acquire; try { pycb(p); } catch(...) {} };
        bool ok = ata_secure_erase_via_hdparm(devnode, cb);
        return ok ? 0 : -1;
    });

    m.def("nvme_sanitize_cli", [](const std::string &devnode, py::function pycb){
        auto cb = [pycb](int p){ py::gil_scoped_acquire acquire; try { pycb(p); } catch(...) {} };
        bool ok = nvme_sanitize_via_cli(devnode, cb);
        return ok ? 0 : -1;
    });

    m.def("hpa_dco_identify", [](const std::string &devnode){
        return hpa_dco_identify(devnode);
    });
}
