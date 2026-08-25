import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from PIL import Image, ImageTk
import json
import base64
import os
import sys

# --- Core Cryptography Logic ---
try:
    from cryptography.fernet import Fernet, InvalidToken
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.backends import default_backend
except ImportError:
    print("Error: 'cryptography' library not found.")
    print("Please install it by running: pip install cryptography")
    sys.exit(1)

# --- Steganography & Helper Functions ---

END_OF_MESSAGE_MARKER = "###END###"

def derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))

def encrypt_data(data: str, password: str) -> str:
    try:
        salt = os.urandom(16)
        key = derive_key(password, salt)
        f = Fernet(key)
        encrypted_data = f.encrypt(data.encode())
        return base64.urlsafe_b64encode(salt + encrypted_data).decode()
    except Exception as e:
        raise Exception(f"Encryption failed: {e}")

def decrypt_data(encrypted_str: str, password: str) -> str:
    try:
        data = base64.urlsafe_b64decode(encrypted_str.encode())
        salt = data[:16]
        encrypted_data = data[16:]
        key = derive_key(password, salt)
        f = Fernet(key)
        decrypted_data = f.decrypt(encrypted_data)
        return decrypted_data.decode()
    except (InvalidToken, TypeError, Exception) as e:
        raise ValueError("Decryption failed: Invalid password or corrupted data.")

def string_to_binary(data: str) -> str:
    return ''.join(format(ord(char), '08b') for char in data)

def binary_to_string(binary_data: str) -> str:
    try:
        num_bytes = len(binary_data) // 8
        byte_list = [binary_data[i*8:(i+1)*8] for i in range(num_bytes)]
        return ''.join(chr(int(byte, 2)) for byte in byte_list)
    except ValueError:
        return ""

def hide_data_in_image(image_path: str, data_to_hide: str, save_path: str):
    try:
        img = Image.open(image_path).convert('RGBA')
    except Exception as e:
        messagebox.showerror("Image Error", f"Failed to open image: {e}")
        return False
        
    binary_data = string_to_binary(data_to_hide + END_OF_MESSAGE_MARKER)
    data_len = len(binary_data)
    
    width, height = img.size
    max_capacity = width * height * 3
    
    if data_len > max_capacity:
        messagebox.showerror("Error", f"Message is too large for this image.\n"
                                      f"Max capacity: {max_capacity // 8} bytes\n"
                                      f"Your data: {len(data_to_hide)} bytes")
        return False

    pixels = img.load()
    data_index = 0
    
    for y in range(height):
        for x in range(width):
            if data_index >= data_len: break
            r, g, b, a = pixels[x, y]
            if data_index < data_len:
                r = (r & 0xFE) | int(binary_data[data_index]); data_index += 1
            if data_index < data_len:
                g = (g & 0xFE) | int(binary_data[data_index]); data_index += 1
            if data_index < data_len:
                b = (b & 0xFE) | int(binary_data[data_index]); data_index += 1
            pixels[x, y] = (r, g, b, a)
        if data_index >= data_len: break
            
    try:
        img.save(save_path, "PNG") 
        return True
    except Exception as e:
        messagebox.showerror("Save Error", f"Failed to save image: {e}")
        return False

def extract_data_from_image(image_path: str) -> str:
    try:
        img = Image.open(image_path).convert('RGBA')
    except Exception as e:
        messagebox.showerror("Image Error", f"Failed to open image: {e}")
        return None
        
    pixels = img.load()
    width, height = img.size
    binary_data = ""
    extracted_string = ""
    
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]
            binary_data += str(r & 1)
            binary_data += str(g & 1)
            binary_data += str(b & 1)
            
            if len(binary_data) % 8000 == 0:
                extracted_string = binary_to_string(binary_data)
                if END_OF_MESSAGE_MARKER in extracted_string:
                    return extracted_string.split(END_OF_MESSAGE_MARKER)[0]
    
    extracted_string = binary_to_string(binary_data)
    marker_index = extracted_string.find(END_OF_MESSAGE_MARKER)
    
    if marker_index != -1:
        return extracted_string[:marker_index]
    else:
        return None

# --- Main Application GUI ---

class StegoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Hide&Lock - Desktop")
        self.geometry("600x650")
        
        # --- Load Icons ---
        try:
            # Set window icon (can use the original full-res)
            self.iconphoto(True, tk.PhotoImage(file='icon_main.png'))
            self.title(" Hide&Lock - Desktop") 
            
            # Main app icon (large, resized)
            img_main = Image.open('icon_main.png').resize((128, 128), Image.Resampling.LANCZOS)
            self.main_icon = ImageTk.PhotoImage(img_main)
            
            # Page icons (small)
            icon_size = (24, 24) # Standard icon size for buttons
            
            img_home = Image.open('icon_home.png').resize(icon_size, Image.Resampling.LANCZOS)
            self.home_icon = ImageTk.PhotoImage(img_home)
            
            img_encrypt = Image.open('icon_encrypt.png').resize(icon_size, Image.Resampling.LANCZOS)
            self.encrypt_icon = ImageTk.PhotoImage(img_encrypt)
            
            img_decrypt = Image.open('icon_decrypt.png').resize(icon_size, Image.Resampling.LANCZOS)
            self.decrypt_icon = ImageTk.PhotoImage(img_decrypt)

            img_text = Image.open('icon_text.png').resize(icon_size, Image.Resampling.LANCZOS)
            self.text_icon = ImageTk.PhotoImage(img_text)

            img_file = Image.open('icon_file.png').resize(icon_size, Image.Resampling.LANCZOS)
            self.file_icon = ImageTk.PhotoImage(img_file)

            img_password = Image.open('icon_password.png').resize(icon_size, Image.Resampling.LANCZOS)
            self.password_icon = ImageTk.PhotoImage(img_password)
            
            # --- NEW: Save Icon ---
            # Using 'icon_file.png' as a save icon, but you can use a dedicated 'icon_save.png'
            img_save = Image.open('icon_file.png').resize(icon_size, Image.Resampling.LANCZOS)
            self.save_icon = ImageTk.PhotoImage(img_save)

            self.image_mode = True
            
        except (tk.TclError, FileNotFoundError, Exception) as e:
            print(f"Icon Error: {e}. Switching to text-only mode.")
            self.image_mode = False
            self.main_icon = None
            self.home_icon = None
            self.encrypt_icon = None
            self.decrypt_icon = None
            self.text_icon = None
            self.file_icon = None
            self.password_icon = None
            self.save_icon = None # NEW
            
        # --- Configure Styles ---
        self.style = ttk.Style(self)
        self.style.theme_use('clam')
        self.style.configure("TButton", padding=6, relief="flat", font=("Arial", 10))
        self.style.configure("Large.TButton", font=("Arial", 12), padding=15)
        # --- NEW: Style for the Save Button ---
        self.style.configure("Save.TButton", font=("Arial", 11, "bold"), foreground="white", background="#28a745") # Green background
        self.style.map("Save.TButton", background=[('active', '#218838')]) # Darker green on hover

        self.style.configure("Header.TLabel", font=("Arial", 24, "bold"), foreground="#2c5aa0")
        self.style.configure("SubHeader.TLabel", font=("Arial", 14), foreground="#555")
        self.style.configure("PageHeader.TLabel", font=("Arial", 18, "bold"), foreground="#2c5aa0")
        
        # --- Create Main Container ---
        container = ttk.Frame(self)
        container.pack(side="top", fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)
        
        self.frames = {}
        for F in (HomePage, EncryptPage, DecryptPage):
            page_name = F.__name__
            frame = F(parent=container, controller=self)
            self.frames[page_name] = frame
            frame.grid(row=0, column=0, sticky="nsew")
            
        self.show_frame("HomePage")
        
    def show_frame(self, page_name):
        frame = self.frames[page_name]
        frame.tkraise()

# --- Home Page (Replicating home.html) ---

class HomePage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        
        center_frame = ttk.Frame(self, padding="40 20")
        center_frame.pack(expand=True)
        
        main_icon_image = controller.main_icon
        main_icon_text = "" if controller.image_mode else "[H&L]"
        
        ttk.Label(center_frame, text=main_icon_text, image=main_icon_image, compound="top").pack(pady=10)
        ttk.Label(center_frame, text="Hide&Lock", style="Header.TLabel").pack(pady=10)
        ttk.Label(center_frame, text="Hide Your Secret Messages", style="SubHeader.TLabel").pack(pady=10)
        
        features_frame = ttk.Frame(center_frame)
        features_frame.pack(pady=30, fill="x")

        encrypt_image = controller.encrypt_icon
        encrypt_text = " Encrypt & Hide\nHide secret messages into images" if controller.image_mode else "[+] Encrypt & Hide"
        
        encrypt_btn = ttk.Button(
            features_frame, 
            text=encrypt_text, image=encrypt_image, compound="left",
            command=lambda: controller.show_frame("EncryptPage"), style="Large.TButton"
        )
        encrypt_btn.pack(fill="x", ipady=10, pady=10)
        
        decrypt_image = controller.decrypt_icon
        decrypt_text = " Extract & Decrypt\nReveal hidden messages from images" if controller.image_mode else "[?] Extract & Decrypt"

        decrypt_btn = ttk.Button(
            features_frame,
            text=decrypt_text, image=decrypt_image, compound="left",
            command=lambda: controller.show_frame("DecryptPage"), style="Large.TButton"
        )
        decrypt_btn.pack(fill="x", ipady=10, pady=10)

# --- Encrypt Page (Replicating encrypt.html) ---

class EncryptPage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding="20 20")
        self.controller = controller
        
        self.cover_image_path = tk.StringVar()
        self.secret_file_path = tk.StringVar()
        self.content_type = tk.StringVar(value="text")
        self.use_password = tk.BooleanVar(value=True)
        
        # --- Navigation Bar ---
        nav_frame = ttk.Frame(self)
        nav_frame.pack(fill="x", pady=(0, 20))
        nav_frame.columnconfigure(1, weight=1)

        home_image = controller.home_icon
        home_text = " Home" if controller.image_mode else "<- Home"
        ttk.Button(nav_frame, text=home_text, image=home_image, compound="left", command=lambda: controller.show_frame("HomePage")).pack(side="left")

        decrypt_image = controller.decrypt_icon
        decrypt_text = " Go to Decrypt" if controller.image_mode else "Go to Decrypt ->"
        ttk.Button(nav_frame, text=decrypt_text, image=decrypt_image, compound="left", command=lambda: controller.show_frame("DecryptPage")).pack(side="right")

        ttk.Label(nav_frame, text="Hide&Lock", style="PageHeader.TLabel").pack(side="left", expand=True)
        
        # --- Form Container (using .GRID) ---
        form_frame = ttk.Frame(self)
        form_frame.pack(fill="both", expand=True)
        form_frame.columnconfigure(0, weight=1)

        # 1. Select Cover Image (Row 0, 1)
        ttk.Label(form_frame, text="1. Select Cover Image", font=("Arial", 12, "bold")).grid(row=0, column=0, sticky="w")
        img_frame = ttk.Frame(form_frame)
        img_frame.grid(row=1, column=0, sticky="ew", pady=5)
        ttk.Button(img_frame, text="Choose Image...", command=self.select_cover_image).pack(side="left")
        ttk.Label(img_frame, textvariable=self.cover_image_path, foreground="#333", wraplength=400).pack(side="left", padx=10)
        
        # 2. Content Type (Row 2, 3)
        ttk.Label(form_frame, text="2. Content Type", font=("Arial", 12, "bold")).grid(row=2, column=0, sticky="w", pady=(10, 0))
        content_frame = ttk.Frame(form_frame)
        content_frame.grid(row=3, column=0, sticky="w", pady=5)
        
        text_image = controller.text_icon
        text_rb_text = " Text Message" if controller.image_mode else "Text Message"
        ttk.Radiobutton(content_frame, text=text_rb_text, image=text_image, compound="left", variable=self.content_type, value="text", command=self.toggle_content_fields).pack(side="left", padx=5)
        
        file_image = controller.file_icon
        file_rb_text = " File" if controller.image_mode else "File"
        ttk.Radiobutton(content_frame, text=file_rb_text, image=file_image, compound="left", variable=self.content_type, value="file", command=self.toggle_content_fields).pack(side="left", padx=5)
        
        # 3. Secret Content (Text) (Row 4)
        self.text_frame = ttk.Frame(form_frame)
        self.text_frame.grid(row=4, column=0, sticky="nsew", pady=5)
        ttk.Label(self.text_frame, text="Secret Message:").pack(anchor="w")
        self.secret_text = scrolledtext.ScrolledText(self.text_frame, height=5, width=60, wrap=tk.WORD, font=("Arial", 10))
        self.secret_text.pack(fill="both", expand=True)
        
        # 3. Secret Content (File) (Row 4)
        self.file_frame = ttk.Frame(form_frame)
        self.file_frame.grid(row=4, column=0, sticky="ew", pady=5)
        ttk.Label(self.file_frame, text="File to Hide:").pack(anchor="w")
        file_btn_frame = ttk.Frame(self.file_frame)
        file_btn_frame.pack(fill="x")
        ttk.Button(file_btn_frame, text="Choose File...", command=self.select_secret_file).pack(side="left")
        ttk.Label(file_btn_frame, textvariable=self.secret_file_path, foreground="#333").pack(side="left", padx=10)
        
        # 4. Password (Row 5, 6, 7)
        ttk.Label(form_frame, text="3. Password", font=("Arial", 12, "bold")).grid(row=5, column=0, sticky="w", pady=(10, 0))
        
        pw_image = controller.password_icon
        pw_text = " Use Password Protection" if controller.image_mode else "Use Password Protection"
        self.pw_check = ttk.Checkbutton(form_frame, text=pw_text, image=pw_image, compound="left", variable=self.use_password, onvalue=True, offvalue=False, command=self.toggle_password_field)
        self.pw_check.grid(row=6, column=0, sticky="w")
        
        self.password_frame = ttk.Frame(form_frame)
        self.password_frame.grid(row=7, column=0, sticky="ew", pady=5)
        ttk.Label(self.password_frame, text="Encryption Password:").pack(anchor="w")
        self.password_entry = ttk.Entry(self.password_frame, show="*", width=50)
        self.password_entry.pack(fill="x")
        
        # 5. Action (Row 8)
        action_image = controller.encrypt_icon
        action_text = " Hide Content" if controller.image_mode else "[+] Hide Content"
        self.action_btn = ttk.Button(form_frame, text=action_text, image=action_image, compound="left", command=self.run_hiding_process, style="Large.TButton")
        self.action_btn.grid(row=8, column=0, sticky="ew", ipady=10, pady=20)
        
        # Set initial UI state
        self.toggle_content_fields()
        self.toggle_password_field()
        
    def toggle_content_fields(self):
        if self.content_type.get() == "text":
            self.file_frame.grid_remove()
            self.text_frame.grid(row=4, column=0, sticky="nsew", pady=5)
        else:
            self.text_frame.grid_remove()
            self.file_frame.grid(row=4, column=0, sticky="ew", pady=5)
            
    def toggle_password_field(self):
        if self.use_password.get():
            self.password_frame.grid(row=7, column=0, sticky="ew", pady=5)
        else:
            self.password_frame.grid_remove()
            
    def select_cover_image(self):
        path = filedialog.askopenfilename(title="Select Cover Image", filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp")])
        if path: self.cover_image_path.set(os.path.basename(path)); self._full_cover_path = path

    def select_secret_file(self):
        path = filedialog.askopenfilename(title="Select File to Hide")
        if path: self.secret_file_path.set(os.path.basename(path)); self._full_secret_file_path = path

    def run_hiding_process(self):
        if not hasattr(self, '_full_cover_path'):
            messagebox.showwarning("Input Error", "Please select a cover image."); return

        data_to_hide = ""
        content_type = self.content_type.get()
        
        if content_type == "text":
            data_to_hide = self.secret_text.get("1.0", tk.END).strip()
            if not data_to_hide: messagebox.showwarning("Input Error", "Please enter a secret message."); return
        
        elif content_type == "file":
            if not hasattr(self, '_full_secret_file_path'):
                messagebox.showwarning("Input Error", "Please select a file to hide."); return
            try:
                with open(self._full_secret_file_path, "rb") as f: file_bytes = f.read()
                file_info = {"name": os.path.basename(self._full_secret_file_path), "data": base64.b64encode(file_bytes).decode('utf-8')}
                data_to_hide = json.dumps(file_info)
            except Exception as e: messagebox.showerror("File Error", f"Failed to read secret file: {e}"); return

        password = None
        if self.use_password.get():
            password = self.password_entry.get()
            if not password: messagebox.showwarning("Input Error", "Please enter a password or uncheck 'Use Password'."); return
        
        final_data_to_hide = data_to_hide
        if password:
            try: final_data_to_hide = encrypt_data(data_to_hide, password)
            except Exception as e: messagebox.showerror("Encryption Error", str(e)); return

        save_path = filedialog.asksaveasfilename(title="Save Secure Image As...", defaultextension=".png", filetypes=[("PNG Image", "*.png")])
        if not save_path: return
            
        self.action_btn.config(text="Processing...", state="disabled")
        try:
            success = hide_data_in_image(self._full_cover_path, final_data_to_hide, save_path)
            if success:
                messagebox.showinfo("Success", f"Content successfully hidden in:\n{save_path}")
                self.secret_text.delete("1.0", tk.END); self.cover_image_path.set(""); self.secret_file_path.set(""); self.password_entry.delete(0, tk.END)
        except Exception as e: messagebox.showerror("Hiding Error", f"An error occurred: {e}")
        finally:
            action_image = self.controller.encrypt_icon
            action_text = " Hide Content" if self.controller.image_mode else "[+] Hide Content"
            self.action_btn.config(text=action_text, image=action_image, state="normal")
            
# --- Decrypt Page (Replicating decrypt.html) ---

class DecryptPage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding="20 20")
        self.controller = controller
        
        self.encoded_image_path = tk.StringVar()
        self.has_password = tk.BooleanVar(value=True)
        self.extracted_file_info = None # To store extracted file data

        # --- Navigation Bar ---
        nav_frame = ttk.Frame(self)
        nav_frame.pack(fill="x", pady=(0, 20))
        nav_frame.columnconfigure(1, weight=1)

        encrypt_image = controller.encrypt_icon
        encrypt_text = " Go to Encrypt" if controller.image_mode else "<- Go to Encrypt"
        ttk.Button(nav_frame, text=encrypt_text, image=encrypt_image, compound="left", command=lambda: controller.show_frame("EncryptPage")).pack(side="left")

        home_image = controller.home_icon
        home_text = " Home" if controller.image_mode else "Home ->"
        ttk.Button(nav_frame, text=home_text, image=home_image, compound="left", command=lambda: controller.show_frame("HomePage")).pack(side="right")

        ttk.Label(nav_frame, text="Hide&Lock", style="PageHeader.TLabel").pack(side="left", expand=True)

        # --- Form Container (using .GRID) ---
        form_frame = ttk.Frame(self)
        form_frame.pack(fill="both", expand=True)
        form_frame.columnconfigure(0, weight=1)
        form_frame.rowconfigure(7, weight=1) # Result text expands

        # 1. Select Encoded Image (Row 0, 1)
        ttk.Label(form_frame, text="1. Select Encoded Image", font=("Arial", 12, "bold")).grid(row=0, column=0, sticky="w")
        img_frame = ttk.Frame(form_frame)
        img_frame.grid(row=1, column=0, sticky="ew", pady=5)
        ttk.Button(img_frame, text="Choose Image...", command=self.select_encoded_image).pack(side="left")
        ttk.Label(img_frame, textvariable=self.encoded_image_path, foreground="#333", wraplength=400).pack(side="left", padx=10)

        # 2. Password (Row 2, 3, 4)
        ttk.Label(form_frame, text="2. Password", font=("Arial", 12, "bold")).grid(row=2, column=0, sticky="w", pady=(10, 0))
        
        pw_image = controller.password_icon
        pw_text = " Content is Password Protected" if controller.image_mode else "Content is Password Protected"
        ttk.Checkbutton(form_frame, text=pw_text, image=pw_image, compound="left", variable=self.has_password, onvalue=True, offvalue=False, command=self.toggle_password_field).grid(row=3, column=0, sticky="w")

        self.password_frame = ttk.Frame(form_frame)
        self.password_frame.grid(row=4, column=0, sticky="ew", pady=5)
        ttk.Label(self.password_frame, text="Decryption Password:").pack(anchor="w")
        self.password_entry = ttk.Entry(self.password_frame, show="*", width=50)
        self.password_entry.pack(fill="x")

        # 3. Action (Row 5)
        action_image = controller.decrypt_icon
        action_text = " Extract Content" if controller.image_mode else "[?] Extract Content"
        self.action_btn = ttk.Button(form_frame, text=action_text, image=action_image, compound="left", command=self.run_extraction_process, style="Large.TButton")
        self.action_btn.grid(row=5, column=0, sticky="ew", ipady=10, pady=20)
        
        # 4. Result (Row 6, 7)
        ttk.Label(form_frame, text="Extracted Content:", font=("Arial", 12, "bold")).grid(row=6, column=0, sticky="w", pady=(10, 0))
        self.result_text = scrolledtext.ScrolledText(form_frame, height=10, width=60, wrap=tk.WORD, state="disabled", font=("Arial", 10))
        self.result_text.grid(row=7, column=0, sticky="nsew")

        # --- NEW: Save File Button (Row 8) ---
        save_image = controller.save_icon
        save_text = " Save File" if controller.image_mode else "Save File"
        self.save_btn = ttk.Button(form_frame, text=save_text, image=save_image, compound="left", style="Save.TButton", command=self.save_extracted_file)
        self.save_btn.grid(row=8, column=0, sticky="ew", pady=(10,0))
        self.save_btn.grid_remove() # Hide it initially

        # Set initial UI state
        self.toggle_password_field()

    def toggle_password_field(self):
        if self.has_password.get():
            self.password_frame.grid(row=4, column=0, sticky="ew", pady=5)
        else:
            self.password_frame.grid_remove()

    def select_encoded_image(self):
        path = filedialog.askopenfilename(title="Select Encoded Image", filetypes=[("PNG Image", "*.png")])
        if path: self.encoded_image_path.set(os.path.basename(path)); self._full_encoded_path = path
            
    def display_result(self, text):
        self.result_text.config(state="normal")
        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, text)
        self.result_text.config(state="disabled")

    # --- NEW: Function to save the file ---
    def save_extracted_file(self):
        if not self.extracted_file_info:
            messagebox.showerror("Error", "No file data to save.")
            return

        file_info = self.extracted_file_info
        save_path = filedialog.asksaveasfilename(
            title="Save Extracted File",
            initialfile=file_info['name']
        )
        
        if save_path:
            try:
                file_bytes = base64.b64decode(file_info['data'])
                with open(save_path, "wb") as f:
                    f.write(file_bytes)
                messagebox.showinfo("Success", f"File saved to:\n{save_path}")
                # Hide button and clear data after saving
                self.save_btn.grid_remove()
                self.extracted_file_info = None
                self.display_result(f"File '{file_info['name']}' saved successfully.")
            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save file: {e}")

    def run_extraction_process(self):
        # --- Reset UI ---
        self.save_btn.grid_remove() # Hide save button
        self.extracted_file_info = None # Clear old file data
        self.action_btn.config(text="Extracting...", state="disabled")
        self.display_result("")

        if not hasattr(self, '_full_encoded_path'):
            messagebox.showwarning("Input Error", "Please select an image to extract from.");
            self.action_btn.config(text="🔍 Extract Content", state="normal"); return

        password = None
        if self.has_password.get():
            password = self.password_entry.get()
            if not password: 
                messagebox.showwarning("Input Error", "Please enter a password or uncheck the box.");
                self.action_btn.config(text="🔍 Extract Content", state="normal"); return
        
        try:
            extracted_data = extract_data_from_image(self._full_encoded_path)
            if extracted_data is None:
                messagebox.showerror("Error", "No hidden message found in this image.")
                self.action_btn.config(text="🔍 Extract Content", state="normal"); return
            
            final_data = extracted_data
            if password:
                try: final_data = decrypt_data(extracted_data, password)
                except ValueError as e: 
                    messagebox.showerror("Decryption Failed", str(e))
                    self.action_btn.config(text="🔍 Extract Content", state="normal"); return
            
            try:
                file_info = json.loads(final_data)
                if isinstance(file_info, dict) and 'name' in file_info and 'data' in file_info:
                    # --- THIS IS THE UPDATED LOGIC ---
                    # 1. Store file info
                    self.extracted_file_info = file_info
                    # 2. Update text
                    self.display_result(f"File Successfully Extracted:\n\n{file_info['name']}\n\nClick 'Save File' to download.")
                    # 3. Show save button
                    self.save_btn.grid() 
                else: 
                    self.display_result(f"Secret Message Revealed:\n\n{final_data}")
            except json.JSONDecodeError: 
                self.display_result(f"Secret Message Revealed:\n\n{final_data}")

        except Exception as e: 
            messagebox.showerror("Extraction Error", f"An unexpected error occurred: {e}")
        finally:
            action_image = self.controller.decrypt_icon
            action_text = " Extract Content" if self.controller.image_mode else "[?] Extract Content"
            self.action_btn.config(text=action_text, image=action_image, state="normal")

# --- Run the Application ---
if __name__ == "__main__":
    try:
        from PIL import Image, ImageTk
    except ImportError:
        print("Error: 'Pillow' (PIL) library not found.")
        print("Please install it by running: pip install Pillow")
        sys.exit(1)
        
    app = StegoApp()
    app.mainloop()