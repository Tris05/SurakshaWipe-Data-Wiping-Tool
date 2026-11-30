# SecureWipe

SecureWipe is a secure disk-erasure application designed to make IT asset recycling safer by removing sensitive data from storage devices and providing verifiable evidence of the wiping process. It combines a Python desktop interface with a native C++ core for storage-device operations.

## Features

- **Device discovery:** Detects storage devices and retrieves device paths, models, serial numbers, capacity, and rotational status.
- **Multiple wiping methods:** Supports block-level overwriting, ATA Secure Erase through `hdparm`, and NVMe sanitization through `nvme-cli`.
- **Desktop interface:** Provides a PySide6-based interface for device selection, wipe execution, and progress reporting.
- **HPA/DCO inspection:** Retrieves device configuration information associated with Host Protected Area (HPA) and Device Configuration Overlay (DCO).
- **Wipe certificates:** Generates JSON records and digitally signed PDF certificates documenting the wipe operation.
- **Verification:** Performs random sector sampling and SHA-256-based readback checks to help assess the erasure process.
- **Native Python integration:** Uses PyBind11 to expose C++ storage operations as functions callable from Python.

## Architecture

```text
PySide6 Desktop Interface
          |
   Python Application
 (Workflow / Certificates /
  Verification / Logging)
          |
      PyBind11
          |
    C++ Native Core
  +----------------------+
  | Device Discovery    |
  | Block Overwriting   |
  | ATA Erase Wrapper  |
  | NVMe Sanitize      |
  | HPA/DCO Inspection |
  +----------------------+
          |
  Linux Block Devices
  /dev/* and /sys/block
```

## Technology Stack

| Component | Technologies |
|---|---|
| Desktop UI | Python, PySide6 |
| Native core | C++ |
| Language bindings | PyBind11 |
| Storage discovery | Linux sysfs, ioctl, BLKGETSIZE64 |
| Block I/O | POSIX file descriptors, O_DIRECT, fsync |
| ATA operations | `hdparm` |
| NVMe operations | `nvme-cli` |
| Certificates | JSON, signed PDF, OpenSSL |
| Verification | Sector readback, SHA-256 |

## Installation

SecureWipe is intended to be run in a Linux environment, preferably a virtual machine with a dedicated test disk attached.

### 1. Install system dependencies

```bash
sudo apt update
sudo apt install -y build-essential cmake python3-dev python3-pip \
  libsgutils2-dev libudev-dev nvme-cli hdparm git
```

### 2. Clone the repository

```bash
git clone <repository-url>
cd SecureWipe
```

### 3. Install the Python package

```bash
pip install .
```

The installation builds or installs the Python package and its C++ extension, depending on the project's packaging configuration.

## Running the Application

Launch the desktop interface:

```bash
sudo python3 -m securewipe.ui_app
```

Root privileges are required for direct storage-device operations.

## C++ Core

The native extension is exposed as `secure_wipe_core` and provides:

| Function | Description |
|---|---|
| `scan_devices()` | Enumerates storage devices and returns device metadata |
| `start_overwrite(devnode, chunk_kib, progress_cb)` | Performs sequential block overwriting and reports progress |
| `ata_secure_erase_hdparm(devnode, progress_cb)` | Invokes ATA Secure Erase through `hdparm` |
| `nvme_sanitize_cli(devnode, progress_cb)` | Invokes NVMe sanitization through the CLI |
| `hpa_dco_identify(devnode)` | Retrieves HPA/DCO identification output |

The C++ core is integrated with Python using PyBind11, allowing the UI and application logic to call native functions directly.

## Certificate Signing Keys

Generate an RSA private key and corresponding public key using OpenSSL:

```bash
openssl genpkey -algorithm RSA -out private.pem -pkeyopt rsa_keygen_bits:3072
openssl rsa -in private.pem -pubout -out public.pem
```

- `private.pem` is used for signing and must be kept secure.
- `public.pem` can be distributed to certificate verifiers to validate signatures.

Never commit private signing keys to GitHub or include them in public releases.

## Verification

SecureWipe uses random sector sampling and SHA-256 hashing as part of its readback verification process. Verification results and wipe metadata can be included in the generated certificate.

Sampling-based verification is not equivalent to proving that every physical storage location has been erased. Verification claims should be interpreted according to the wipe method, storage technology, device behavior, and applicable sanitization standard.

## Safety

**Data destruction is irreversible.**

- Use only disks you own or are explicitly authorized to erase.
- Test using a dedicated spare drive or disposable virtual disk.
- Verify the selected device path, model, serial number, and capacity before starting.
- Do not use your operating system's primary disk as a test device.
- Keep signing keys securely stored.
- Do not treat a completed progress bar as independent proof of successful sanitization.

SecureWipe is a project for trustworthy IT asset recycling and data sanitization, with an emphasis on transparency, verification, and responsible reuse of storage hardware.
