import customtkinter as ctk
import tkinter as tk
from PIL import Image
import queue
from tkinter import filedialog
import os


class App(ctk.CTk):
    UI_POLL_MS = 33

    def __init__(self, network, ft):
        super().__init__()

        # ----------------------------
        # Window
        # ----------------------------
        self.title("Transferr")
        self.geometry("1000x800")
        self.minsize(850, 650)
        self.resizable(True, True)

        # ----------------------------
        # References
        # ----------------------------
        self.network = network
        self.ft = ft

        # ----------------------------
        # State
        # ----------------------------
        self.save_folder = os.path.join(
            os.path.abspath(os.sep),
            "Saved"
        )

        self.path = os.path.join(
            os.path.abspath(os.sep),
            "home/ali/test"
        )

        self.selected_paths = []
        self._sorted_paths = []

        self.files_bar_value = 0
        self.files_row_length = 0

        self.guess = False
        self.labels = []
        self.showing = []
        self.grid_showing = []
        self.paths_showing = []
        self.label_paths = []
        self.selected_showing = []

        self.max_columns = 4
        self.max_rows = 10

        # ----------------------------
        # Images
        # ----------------------------
        self.picture_image = self._load_icon(
            "image_symbol.png"
        )

        self.video_image = self._load_icon(
            "video_symbol.png"
        )

        self.script_image = self._load_icon(
            "script_symbol.png"
        )

        self.folder_image = self._load_icon(
            "folder_symbol.png"
        )

        self.file_image = self._load_icon(
            "file_symbol.png"
        )

        # ----------------------------
        # Root layout
        # ----------------------------
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ----------------------------
        # Header
        # ----------------------------
        self.header_frame = ctk.CTkFrame(
            self,
            corner_radius=0
        )

        self.header_frame.grid(
            row=0,
            column=0,
            sticky="ew"
        )

        self.header_frame.grid_columnconfigure(
            1,
            weight=1
        )

        self.title_label = ctk.CTkLabel(
            self.header_frame,
            text="Transferr",
            font=ctk.CTkFont(
                size=28,
                weight="bold"
            )
        )

        self.title_label.grid(
            row=0,
            column=0,
            padx=(24, 8),
            pady=18
        )

        self.status_label = ctk.CTkLabel(
            self.header_frame,
            text="Not connected",
            text_color=("gray35", "gray70")
        )

        self.status_label.grid(
            row=0,
            column=1,
            sticky="w",
            padx=12
        )

        self.connect_button = ctk.CTkButton(
            self.header_frame,
            text="Connect",
            width=120,
            height=38,
            command=self.start_connection_debug
        )

        self.connect_button.grid(
            row=0,
            column=2,
            padx=24,
            pady=14
        )

        # ----------------------------
        # Main frame
        # ----------------------------
        self.frame = ctk.CTkFrame(
            self,
            corner_radius=12
        )

        self.frame.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=18,
            pady=(0, 18)
        )

        self.frame.grid_columnconfigure(
            0,
            weight=1
        )

        self.frame.grid_rowconfigure(
            1,
            weight=1
        )

        # ----------------------------
        # Controls
        # ----------------------------
        self.controls_frame = ctk.CTkFrame(
            self.frame,
            fg_color="transparent"
        )

        self.controls_frame.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=16,
            pady=(16, 10)
        )

        for column in range(3):
            self.controls_frame.grid_columnconfigure(
                column,
                weight=1
            )

        self.select_files_btn = ctk.CTkButton(
            self.controls_frame,
            text="Select files",
            height=40,
            command=self._choose_files
        )

        self.select_files_btn.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 8)
        )

        self.select_folder_btn = ctk.CTkButton(
            self.controls_frame,
            text="Select folder",
            height=40,
            command=self._choose_folder
        )

        self.select_folder_btn.grid(
            row=0,
            column=1,
            sticky="ew",
            padx=8
        )

        self.select_saved_folder_button = ctk.CTkButton(
            self.controls_frame,
            text=self._save_folder_text(),
            height=40,
            command=self.choose_save_folder
        )

        self.select_saved_folder_button.grid(
            row=0,
            column=2,
            sticky="ew",
            padx=(8, 0)
        )

        # ----------------------------
        # File grid
        # ----------------------------
        self.files_frame = ctk.CTkScrollableFrame(
            self.frame,
            corner_radius=12
        )

        self.files_frame.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=16,
            pady=10
        )

        for column in range(self.max_columns):
            self.files_frame.grid_columnconfigure(
                column,
                weight=1
            )

        self._create_file_buttons()

        # ----------------------------
        # Bottom actions
        # ----------------------------
        self.action_frame = ctk.CTkFrame(
            self.frame,
            fg_color="transparent"
        )

        self.action_frame.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=16,
            pady=(10, 16)
        )

        self.action_frame.grid_columnconfigure(
            0,
            weight=1
        )

        self.action_frame.grid_columnconfigure(
            1,
            weight=1
        )

        self.delete_selected_btn = ctk.CTkButton(
            self.action_frame,
            text="Clear selected",
            height=40,
            command=self.delete_selected
        )

        self.delete_selected_btn.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 6)
        )

        self.send_selected_btn = ctk.CTkButton(
            self.action_frame,
            text="Send selected",
            height=40,
            command=self.send_selected
        )

        self.send_selected_btn.grid(
            row=0,
            column=1,
            sticky="ew",
            padx=(6, 0)
        )

        # ----------------------------
        # Password
        # ----------------------------
        self.password_entry = ctk.CTkEntry(
            self,
            placeholder_text="Enter password",
            show="•",
            width=280
        )

        self.password_entry.bind(
            "<Return>",
            self.submit_password
        )

        # ----------------------------
        # Connection UI
        # ----------------------------
        self.connected_host_frame = None
        self.connected_host_grid = None

        # ----------------------------
        # Scroll support
        # ----------------------------
        self.bind(
            "<Button-4>",
            self.on_scroll_up
        )

        self.bind(
            "<Button-5>",
            self.on_scroll_down
        )

        # ----------------------------
        # Queue
        # ----------------------------
        self._queue_job = None

        self.check_queue()

    # ============================================================
    # Helpers
    # ============================================================

    def _load_icon(self, filename):
        try:
            image = Image.open(filename)

            return ctk.CTkImage(
                light_image=image,
                dark_image=image,
                size=(40, 40)
            )

        except (FileNotFoundError, OSError):
            return None

    def _save_folder_text(self):
        return self.shorten_name(
            f"Save folder: {self.save_folder}",
            42
        )

    def _create_file_buttons(self):
        for button in self.showing:
            button.destroy()

        self.showing.clear()

        for i in range(
            self.max_rows * self.max_columns
        ):
            row = i // self.max_columns
            column = i % self.max_columns

            button = ctk.CTkButton(
                self.files_frame,
                width=225,
                height=64,
                text="",
                fg_color=("gray90", "gray17"),
                hover_color=("gray80", "gray25"),
                anchor="w",
                corner_radius=8
            )

            button.grid(
                row=row,
                column=column,
                sticky="ew",
                padx=5,
                pady=5
            )

            self.showing.append(button)

    def _refresh_sorted_paths(self):
        self._sorted_paths = sorted(
            self.selected_paths,
            key=str.casefold
        )

    def _choose_files(self):
        paths = filedialog.askopenfiles(
            title="Select files to send"
        )

        if paths:
            self.select_files(paths)

    def _choose_folder(self):
        path = filedialog.askdirectory(
            title="Select folder to send"
        )

        if path:
            self.select_folder(path)

    # ============================================================
    # Main lifecycle
    # ============================================================

    def start(self):
        self.mainloop()
        self.destroy()

    def start_connection(self):
        self.network.setup_connection()

    def start_connection_debug(self):
        self.network.connect_debug()

    # ============================================================
    # Connection UI
    # ============================================================

    def setup_connection_host(self):
        if self.connected_host_frame is not None:
            self.connected_host_frame.destroy()

        self.status_label.configure(
            text="Searching for connections..."
        )

        self.connected_host_frame = ctk.CTkFrame(
            self,
            corner_radius=12
        )

        self.connected_host_frame.place(
            relx=0.5,
            rely=0.5,
            anchor="center",
            relwidth=0.8,
            relheight=0.7
        )

        header = ctk.CTkLabel(
            self.connected_host_frame,
            text="Searching for connections",
            font=ctk.CTkFont(
                size=26,
                weight="bold"
            )
        )

        header.pack(
            pady=(30, 20)
        )

        self.connected_host_grid = ctk.CTkFrame(
            self.connected_host_frame,
            fg_color="transparent"
        )

        self.connected_host_grid.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=20
        )

    def add_user_to_connected_frame(self, user):
        if self.connected_host_grid is None:
            return

        ctk.CTkButton(
            self.connected_host_grid,
            text=user,
            width=220,
            height=55
        ).pack(
            pady=6
        )

    def setup_connection_connected(self):
        pass

    # ============================================================
    # Scrolling
    # ============================================================

    def on_scroll_up(self, event=None):
        if self.files_bar_value < self.files_row_length:
            self.files_bar_value += 1
            self.visualization()

    def on_scroll_down(self, event=None):
        if self.files_bar_value > 0:
            self.files_bar_value -= 1
            self.visualization()

    # ============================================================
    # Password
    # ============================================================

    def submit_password(self, event=None):
        password = self.password_entry.get()

        self.password_entry.pack_forget()

        self.network.send_pass(password)

    # ============================================================
    # Queue
    # ============================================================

    def check_queue(self):
        processed = 0

        while True:
            try:
                item = self.network.queue.get_nowait()

            except queue.Empty:
                break

            self._handle_queue_item(item)

            processed += 1

            # Safety limit so a huge queue cannot freeze Tkinter.
            if processed >= 100:
                break

        self._queue_job = self.after(
            self.UI_POLL_MS,
            self.check_queue
        )

    def _handle_queue_item(self, item):
        command = item.get("command")

        if command == "setup_connection_host":
            self.setup_connection_host()

        elif command == "user_connected":
            self.add_user_to_connected_frame(
                item.get("info")
            )

        elif command == "setup_connection_connected":
            self.setup_connection_connected()

        elif command == "password_handshake":
            self.setup()

        elif command == "ready_to_guess":
            self.password_entry.pack(
                pady=12
            )

        elif command == "hosting":
            self.status_label.configure(
                text="No host found. Hosting..."
            )

            self.after(
                3000,
                lambda: self.status_label.configure(
                    text="Hosting"
                )
            )

        elif command == "search_for_connections":
            self.setup_host()

        elif command == "destroy_connect_btn":
            self.connect_button.grid_remove()

        elif command == "setup":
            self.setup()

        elif command == "setup_password":
            self.password_entry.pack(
                pady=12
            )

    # ============================================================
    # Main UI
    # ============================================================

    def setup(self):
        if self.connected_host_frame is not None:
            self.connected_host_frame.place_forget()

        self.frame.grid()

        self.status_label.configure(
            text="Ready"
        )

        self.password_entry.pack_forget()

        self.files_bar_value = 0

        self._refresh_sorted_paths()

        self.display()

    def visualization(self):
        self.display()

    def display(
        self,
        max_name_length=30,
        max_columns=4,
        max_rows=10
    ):
        self.max_columns = max_columns
        self.max_rows = max_rows

        paths = self._sorted_paths

        visible_count = (
            max_rows * max_columns
        )

        max_scroll = max(
            0,
            len(paths) - visible_count
        )

        start = min(
            self.files_bar_value * max_columns,
            max_scroll
        )

        end = start + visible_count

        current_paths = paths[start:end]

        self.files_row_length = max(
            0,
            (
                len(paths)
                + max_columns
                - 1
            ) // max_columns
            - max_rows
        )

        for i, button in enumerate(
            self.showing
        ):
            if i < len(current_paths):
                path = current_paths[i]

                name = self.shorten_name(
                    os.path.basename(path),
                    max_name_length
                )

                button.configure(
                    text=name,
                    command=lambda p=path:
                        self.delete_path(p)
                )

                button.grid()

            else:
                button.grid_remove()

    # ============================================================
    # File selection
    # ============================================================

    def select_files(self, paths):
        changed = False

        for path in paths:
            file_path = getattr(
                path,
                "name",
                path
            )

            if file_path not in self.selected_paths:
                self.selected_paths.append(
                    file_path
                )

                changed = True

            # askopenfiles() returns open file objects.
            if hasattr(path, "close"):
                try:
                    path.close()
                except OSError:
                    pass

        if changed:
            self._refresh_sorted_paths()

            self.files_bar_value = 0

            self.display()

    def select_folder(self, path):
        if (
            not path
            or path in self.selected_paths
        ):
            return

        self.selected_paths.append(path)

        self._refresh_sorted_paths()

        self.files_bar_value = 0

        self.display()

    def selected_files_update(self):
        self._refresh_sorted_paths()

        self.display()

    def delete_selected(self):
        self.selected_paths.clear()

        self._sorted_paths.clear()

        self.files_bar_value = 0

        self.display()

    def delete_path(self, path=None):
        if path is None:
            return

        try:
            self.selected_paths.remove(path)

        except ValueError:
            return

        self._refresh_sorted_paths()

        self.selected_files_update()

    def send_selected(self):
        if not self.selected_paths:
            return

        self.ft.send_chosen(
            self.selected_paths
        )

    # ============================================================
    # File utilities
    # ============================================================

    def open_file(self, path):
        if os.path.isdir(path):
            self.path = path

        elif os.path.isfile(path):
            if hasattr(os, "startfile"):
                os.startfile(path)

            else:
                import subprocess

                subprocess.Popen(
                    ["xdg-open", path]
                )

        else:
            print("file is corrupted")

    def back(self):
        self.path = os.path.dirname(
            self.path
        )

        self.display_files_and_folders_in_folder()

    def choose_save_folder(self):
        folder = filedialog.askdirectory(
            initialdir=self.save_folder,
            title="Choose save folder"
        )

        if not folder:
            return

        self.save_folder = folder

        self.ft.save_folder = folder

        self.select_saved_folder_button.configure(
            text=self._save_folder_text()
        )

    @staticmethod
    def shorten_name(
        name,
        max_name_length
    ):
        extension = os.path.splitext(
            name
        )[1]

        if len(name) > max_name_length:
            if len(extension) > 4:
                extension = extension[-4:]

            name = (
                name[
                    :max_name_length
                    - len(extension)
                    - 2
                ]
                + ".."
                + extension
            )

        return name