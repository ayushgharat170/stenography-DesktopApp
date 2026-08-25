# Hide&Lock - Desktop Steganography App

A desktop application to secretly hide and encrypt messages or files inside images using steganography and password-based encryption.

---

## Features

### 🏠 Home Page
- Clean landing screen with app branding
- One-click navigation to Encrypt or Decrypt pages

### 🔒 Encrypt & Hide
- **Hide Text Messages** — Type any secret message and embed it invisibly into an image
- **Hide Files** — Embed any file (documents, images, etc.) directly into a cover image
- **Password Protection** — Encrypts your data using AES (Fernet) with PBKDF2-HMAC-SHA256 key derivation before hiding
- **Toggle Password** — Option to hide data without encryption if no password is needed
- Saves the output as a lossless **PNG** to preserve hidden data integrity

### 🔓 Extract & Decrypt
- **Extract Hidden Data** — Reads the LSB-encoded data from any encoded PNG image
- **Password Decryption** — Decrypts extracted data using the correct password
- **Auto-detects content type** — Automatically identifies whether the hidden content is a text message or a file
- **Save Extracted File** — If a file was hidden, a Save button appears to download it to your system
- Toggle password checkbox if the image was hidden without encryption

### 🧭 Navigation
- App name **Hide&Lock** centered in the nav bar on every page
- Quick-switch buttons on both sides of the nav bar:
  - Encrypt page: `Home` (left) | `Go to Decrypt` (right)
  - Decrypt page: `Go to Encrypt` (left) | `Home` (right)

### 🔐 Security
- AES-128 symmetric encryption via **Fernet**
- **PBKDF2-HMAC-SHA256** with 100,000 iterations for key derivation
- Random 16-byte salt generated per encryption — no two encryptions are alike
- Invalid password or tampered data raises a clear decryption error

### 🖼️ Steganography Engine
- Uses **LSB (Least Significant Bit)** technique on RGB channels
- Supports cover images in PNG, JPG, JPEG, BMP (always saved as PNG)
- Capacity check — warns if the message is too large for the selected image
- End-of-message marker ensures clean and accurate data extraction

---

## Requirements

```
pip install cryptography Pillow
```

## Run

```
python stego_app.py
```
