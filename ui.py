import customtkinter as ctk
import tkinter as tk
from PIL import Image, ImageDraw
import queue
from collections import deque
from tkinter import filedialog
import os
import threading
import socket
import time

ctk.set_widget_scaling(1.0)
ctk.set_window_scaling(1.0)

WINDOW_WIDTH_FRACTION = 0.9
WINDOW_HEIGHT_FRACTION = 0.85
PADDING_DIVISOR = 60
TOOLBAR_HEIGHT_DIVISOR = 14
BOTTOM_PANEL_DIVISOR = 5
RIGHT_COLUMN_DIVISOR = 3
GRID_COLUMNS = 4
GRID_ROWS = 10
TOOLBAR_BUTTON_WIDTH_DIVISOR = 9
SAVE_BUTTON_WIDTH_DIVISOR = 4
NAME_FRAME_WIDTH_DIVISOR = 3
NAME_FRAME_HEIGHT_DIVISOR = 3
FONT_SIZE_DIVISOR = 62
MIN_FONT_SIZE = 12
CHARACTER_WIDTH_RATIO = 0.65
DISCOVERY_FONT_DIVISOR = 20
DISCOVERY_LIST_WIDTH_DIVISOR = 2
DISCOVERY_LIST_HEIGHT_DIVISOR = 2
DISCOVERY_BUTTON_HEIGHT_DIVISOR = 10
HISTORY_MAX_ENTRIES = 10
DOWNLOAD_REFRESH_MS = 100
STATUS_CLEAR_MS = 5000
SAVE_ICON_NAME = "save_symbol.png"

PANEL_COLOR = ("gray86", "gray17")
FILE_BUTTON_COLOR = ("gray78", "gray28")
BUTTON_TEXT_COLOR = ("gray10", "gray90")
MUTED_TEXT_COLOR = ("gray40", "gray60")
ACCENT_COLOR = "#2FA572"
ACCENT_HOVER_COLOR = "#106A43"
DANGER_COLOR = "#C0392B"
DANGER_HOVER_COLOR = "#962D22"
DOWNLOAD_COLOR = "#E5B800"


class App(ctk.CTk):
    def __init__(self,network,ft):
        super().__init__()
        self.compute_layout()
        self.create_fonts()
        #gui main
        self.title("Transfer Window")
        self.geometry(self.window_geometry)
        self.resizable(False,False)
        #queues
        self.ft = ft
        self.network = network
        #gui setup
        self.file_icons = {kind:self.load_file_icon(kind) for kind in ("folder","image","video","file")}
        self.save_icon = self.load_save_icon()
        self.bind("<Button-4>",self.on_scroll_up)
        self.bind("<Button-5>",self.on_scroll_down)
        
        self.discovery_progress = None
        self.init_session()
        self.check_queue()
        self.check_request_queue()

    def init_session(self):
        self.request_queue = queue.Queue()
        self.save_folder = self.ft.save_folder
        self.stop_sender = threading.Event()
        self.guess = False
        self.labels = []
        self.path = os.path.join(os.path.abspath(os.sep),"home/ali/test")
        self.showing = []
        self.selected_paths = []
        self.files_bar_value = 0
        self.files_row_length = 0
        self.grid_showing=[]
        self.paths_showing = []
        self.label_paths = []
        self.connection_labels = []
        self.discoverd_addr_btns_with_addr = {}
        self.files_frame = None
        self.is_setup_done = False
        self.peer_name = "your peer"
        self.pending_send_paths = []
        self.default_send_name = ""
        self.current_request = None
        self.pending_downloads = deque()
        self.active_download = None
        self.is_downloading = False
        self.download_job = None
        self.status_job = None
        self.received_history = []

        self.no_request = True

    def compute_layout(self):
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        self.window_width = int(screen_width * WINDOW_WIDTH_FRACTION)
        self.window_height = int(screen_height * WINDOW_HEIGHT_FRACTION)
        offset_x = (screen_width - self.window_width) // 2
        offset_y = (screen_height - self.window_height) // 2
        self.window_geometry = f"{self.window_width}x{self.window_height}+{offset_x}+{offset_y}"

        self.padding = self.window_height // PADDING_DIVISOR
        self.font_size = max(MIN_FONT_SIZE,self.window_height // FONT_SIZE_DIVISOR)
        self.icon_size = self.font_size * 2
        self.character_width = max(1,int(self.font_size * CHARACTER_WIDTH_RATIO))

        self.toolbar_height = self.window_height // TOOLBAR_HEIGHT_DIVISOR
        self.toolbar_width = self.window_width - 2 * self.padding
        self.toolbar_padding = self.padding // 2
        self.toolbar_button_height = self.toolbar_height - 2 * self.toolbar_padding
        self.toolbar_button_width = self.window_width // TOOLBAR_BUTTON_WIDTH_DIVISOR
        self.save_button_width = self.window_width // SAVE_BUTTON_WIDTH_DIVISOR
        self.save_path_max_length = max(10,self.save_button_width // self.character_width - len("Save to: "))
        self.content_top = self.padding + self.toolbar_height + self.padding

        estimated_bottom_height = self.window_height // BOTTOM_PANEL_DIVISOR
        available_grid_height = (
            self.window_height
            - self.content_top
            - estimated_bottom_height
            - 2 * self.padding
        )

        self.grid_columns = GRID_COLUMNS
        self.grid_rows = GRID_ROWS
        self.button_height = available_grid_height // self.grid_rows
        self.files_height = self.button_height * self.grid_rows

        target_right_width = self.window_width // RIGHT_COLUMN_DIVISOR
        available_grid_width = self.window_width - 3 * self.padding - target_right_width
        self.button_width = available_grid_width // self.grid_columns
        self.files_width = self.button_width * self.grid_columns
        self.right_width = self.window_width - 3 * self.padding - self.files_width

        self.left_x = self.padding
        self.right_x = self.files_width + 2 * self.padding
        self.bottom_y = self.content_top + self.files_height + self.padding
        self.bottom_height = self.window_height - self.bottom_y - self.padding
        self.max_name_length = (self.button_width - self.font_size - 10) // self.character_width

        self.name_frame_width = self.window_width // NAME_FRAME_WIDTH_DIVISOR
        self.name_frame_height = self.window_height // NAME_FRAME_HEIGHT_DIVISOR
        self.name_frame_x = (self.window_width - self.name_frame_width) // 2
        self.name_frame_y = (self.window_height - self.name_frame_height) // 2

        self.discovery_font_size = self.window_height // DISCOVERY_FONT_DIVISOR
        self.discovery_list_width = self.window_width // DISCOVERY_LIST_WIDTH_DIVISOR
        self.discovery_list_height = self.window_height // DISCOVERY_LIST_HEIGHT_DIVISOR
        self.discovery_button_height = self.window_height // DISCOVERY_BUTTON_HEIGHT_DIVISOR
    def create_fonts(self):
        self.text_font = ctk.CTkFont(size=self.font_size)
        self.bold_font = ctk.CTkFont(size=self.font_size,weight="bold")
        self.large_font = ctk.CTkFont(size=self.font_size + 2)
        self.title_font = ctk.CTkFont(size=self.font_size + 4,weight="bold")
        self.discovery_title_font = ctk.CTkFont(size=self.discovery_font_size,weight="bold")
    def load_file_icon(self,kind):
        size = self.font_size + 4
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),"Images",kind + "_symbol.png")
        if os.path.isfile(path):
            icon = Image.open(path)
        else:
            icon = Image.new("RGBA",(32,32))
            draw = ImageDraw.Draw(icon)
            if kind == "folder":
                draw.rounded_rectangle((2,5,14,15),3,fill="#D7952C")
                draw.rounded_rectangle((2,9,30,27),3,fill="#F4BD50")
            elif kind == "image":
                draw.rounded_rectangle((2,4,30,28),4,fill="#398B71")
                draw.ellipse((7,8,12,13),fill="white")
                draw.polygon([(5,24),(12,16),(16,20),(22,12),(28,24)],fill="white")
            elif kind == "video":
                draw.rounded_rectangle((1,5,31,27),5,fill="#8063BC")
                draw.polygon([(13,10),(23,16),(13,22)],fill="white")
            else:
                draw.polygon([(6,2),(19,2),(26,9),(26,30),(6,30)],fill="#5688BF")
                draw.polygon([(19,2),(19,9),(26,9)],fill="#BCD9F5")
                draw.line((10,16,22,16),fill="white",width=2)
                draw.line((10,21,19,21),fill="white",width=2)
        return ctk.CTkImage(light_image=icon,dark_image=icon,size=(size,size))
    def get_file_icon(self,path):
        if os.path.isdir(path):
            return self.file_icons["folder"]
        ext = os.path.splitext(path)[1].lower()
        if ext in (".jpg",".jpeg",".png",".gif",".bmp",".webp",".svg",".ico",".tif",".tiff",".heic",".heif",".avif",".jfif"):
            return self.file_icons["image"]
        if ext in (".mp4",".mov",".mkv",".avi",".webm",".wmv",".m4v",".flv",".mpeg",".mpg",".3gp",".ts",".mts",".m2ts",".ogv"):
            return self.file_icons["video"]
        return self.file_icons["file"]
    def load_save_icon(self):
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),"Images",SAVE_ICON_NAME)
        if not os.path.isfile(icon_path):
            return None
        image = Image.open(icon_path)
        return ctk.CTkImage(light_image=image,dark_image=image,size=(self.icon_size,self.icon_size))
    def start(self,debug=False):
        """
        Enables mainloop
        """
        if debug:
                self.discovery_frame = ctk.CTkLabel(self)
                self.setup()
        else:
            self.setup_discovery_ui()
            self.network.discover()
        self.mainloop()
    def setup_discovery_ui(self):
        """
        Initiate the udp discovery ui
        """
        self.discovery_frame = ctk.CTkFrame(self,width=self.window_width,height=self.window_height,fg_color="transparent")
        self.discovery_frame.pack_propagate(False)
        title = ctk.CTkLabel(self.discovery_frame,text="Transferr",font=self.discovery_title_font)
        subtitle = ctk.CTkLabel(self.discovery_frame,text="Looking for devices on your network",font=self.large_font)
        self.discovery_progress = ctk.CTkProgressBar(self.discovery_frame,width=self.discovery_list_width,mode="indeterminate",progress_color=ACCENT_COLOR)
        self.discovery_frame_grid = ctk.CTkScrollableFrame(self.discovery_frame,width=self.discovery_list_width,height=self.discovery_list_height,label_text="Available devices",label_font=self.bold_font)
        self.discovery_hint = ctk.CTkLabel(self.discovery_frame_grid,text="No devices found yet.\nMake sure the other device is on the same network and has Transferr open.",font=self.text_font,text_color=MUTED_TEXT_COLOR,justify="center")
        title.pack(pady=(self.window_height // 8,0))
        subtitle.pack(pady=(self.padding,self.padding))
        self.discovery_progress.pack(pady=(0,self.padding))
        self.discovery_frame_grid.pack()
        self.discovery_hint.pack(pady=self.padding)
        self.discovery_frame.pack()
        self.discovery_progress.start()
    def add_user_to_connected_frame(self,addr,name):
        """
        Adds a user to the discovery frame with the given address.
        Adds the button and address to a list to track them.

        Args:
            addr (str): address given.
        """
        l = ctk.CTkButton(self.discovery_frame_grid,text=name,height=self.discovery_button_height,font=self.title_font,corner_radius=10)
        l.configure(command = lambda addr2 = addr, label = l: self.connect_with_addr(addr2,label,name))
        l.pack(fill="x",pady=self.padding // 2)
        self.discoverd_addr_btns_with_addr[addr] = l
        self.update_discovery_hint()
    def update_discovery_hint(self):
        if self.discoverd_addr_btns_with_addr:
            self.discovery_hint.pack_forget()
        else:
            self.discovery_hint.pack(pady=self.padding)
    def connect_with_addr(self,addr,l,name):
        self.peer_name = name
        l.configure(text=f"Requesting to connect to {name}...",command=None)
        self.network.send_connection_request(addr)
    def accept_pairing(self,addr,name):
        self.peer_name = name
        self.network.accept_connection(addr)
    def on_scroll_up(self, event):
        """
        When scrolling up, get the widget with the current mouse coordinates 
        to see if you're scrolling on a widget. if u are, change the scroll bar value and refresh display
        """
        widget = self.winfo_containing(
            event.x_root,
            event.y_root
        )
        
        while widget:
            if widget == self.files_frame:
                if self.files_bar_value < self.files_row_length:
                    self.files_bar_value += 1
                    self.visualization()
                return
            widget = widget.master
    def on_scroll_down(self,event):
        """
        When scrolling down, get the widget with the current mouse coordinates 
        to see if you're scrolling on a widget. if u are, change the scroll bar value and refresh display
        """

        widget = self.winfo_containing(
            event.x_root,
            event.y_root
        )
        print(widget)
        while widget:
            if widget == self.files_frame:
                if self.files_bar_value > 0:
                    self.files_bar_value -= 1
                    self.visualization()
                return
            widget = widget.master
    def check_request_queue(self):
        if self.is_setup_done and self.no_request and self.request_queue.qsize() > 0:
            self.file_send_request_ui(self.request_queue.get_nowait())
        self.after(100,self.check_request_queue)
    def check_queue(self):
        """
        Check networking queue to change any ui functions 
        """
        # queue for commands to manage ui through separate threads
        try:
            item = self.network.queue.get_nowait()
            command = item["command"]
            if command == "discovered_ip":
                ip = item["ip"]
                port = item["port"]
                name = item["name"]
                self.add_user_to_connected_frame((ip,port),name)
            elif command == "connection_request_received":
                addr = item["addr"]
                name = item["name"]
                for addr1,l in self.discoverd_addr_btns_with_addr.items():
                    if addr1 == addr:
                        l.configure(text=f"{name} would like to pair. Click to pair.",command=lambda addr2 = addr, name2 = name: self.accept_pairing(addr2,name2))
            elif command == "stop_discovery":
                addr = item["addr"]
                addresses = []
                for addr1,l in self.discoverd_addr_btns_with_addr.items():
                    if addr1 == addr:
                        l.destroy()
                        addresses.append(addr)
                for addr in addresses:
                    del self.discoverd_addr_btns_with_addr[addr]
                self.update_discovery_hint()
            elif command == "disconnected":
                print("Disconnected: ", item.get("reason"))
                self.reset()
            elif command == "start_file_selection" and not self.is_setup_done:
                threading.Thread(target=self.send_worker,args=(self.ft,self.stop_sender),daemon=True).start()
                self.setup()
            # elif command == "received_file_send_request":
            #     data = item['data']
            #     print(data)
               
            #     self.file_send_request_ui(size,file_sizes,byte_size,name)
            elif command == "sent_file_ui":
                self.start_download_display()
            elif command == "sent_file_ui_sent":
                pass
        except queue.Empty:
            pass
        except Exception as e:
            print(e)
        finally:
            self.after(10,self.check_queue)


    def setup(self):
        """
        Refreshes labels, and sets up the area to allow for widgets of files to be added.
        Includes adding the modification buttons, and initializing the grid button widgets 
        """
        #remove past labels and place needed ui and show files
        for l in self.labels:
            l.destroy()
        self.discovery_frame.pack_forget()
        if self.discovery_progress is not None:
            self.discovery_progress.stop()
        self.selected_showing = []
        self.build_toolbar()
        self.build_files_area()
        self.build_request_panel()
        self.build_history_panel()
        self.build_downloads_panel()
        self.build_name_frame()
        self.refresh_display_buttons()
        self.is_setup_done = True
    def build_toolbar(self):
        self.toolbar = ctk.CTkFrame(self,width=self.toolbar_width,height=self.toolbar_height,corner_radius=10,fg_color=PANEL_COLOR)
        self.toolbar.pack_propagate(False)
        self.toolbar.place(x=self.padding,y=self.padding)
        button_options = {
            "width":self.toolbar_button_width,
            "height":self.toolbar_button_height,
            "font":self.bold_font,
            "corner_radius":8
        }
        self.select_files_btn = ctk.CTkButton(self.toolbar,command = lambda: self.select_files(tk.filedialog.askopenfiles(title="Select files to send: ")),text="Select files",**button_options)
        self.select_folder_btn = ctk.CTkButton(self.toolbar,command = lambda: self.select_folder(tk.filedialog.askdirectory(title="Select folder to send: ")),text="Select folder",**button_options)
        self.delete_selected_btn = ctk.CTkButton(self.toolbar,command=self.delete_selected,text='Delete selected',fg_color=DANGER_COLOR,hover_color=DANGER_HOVER_COLOR,**button_options)
        self.send_selected_btn = ctk.CTkButton(self.toolbar,command=self.open_name_frame,text='Send selected',fg_color=ACCENT_COLOR,hover_color=ACCENT_HOVER_COLOR,**button_options)
        self.select_saved_folder_button = ctk.CTkButton(
            self.toolbar,
            width=self.save_button_width,
            height=self.toolbar_button_height,
            font=self.text_font,
            corner_radius=8,
            fg_color="transparent",
            border_width=2,
            text_color=BUTTON_TEXT_COLOR,
            command=self.choose_save_folder
        )
        self.status_label = ctk.CTkLabel(self.toolbar,text="",font=self.text_font,text_color=MUTED_TEXT_COLOR,anchor="w")
        self.select_files_btn.pack(side="left",padx=(self.toolbar_padding,0),pady=self.toolbar_padding)
        self.select_folder_btn.pack(side="left",padx=(self.toolbar_padding,0),pady=self.toolbar_padding)
        self.delete_selected_btn.pack(side="left",padx=(self.toolbar_padding,0),pady=self.toolbar_padding)
        self.send_selected_btn.pack(side="left",padx=(self.toolbar_padding,0),pady=self.toolbar_padding)
        self.select_saved_folder_button.pack(side="right",padx=self.toolbar_padding,pady=self.toolbar_padding)
        self.status_label.pack(side="left",fill="x",expand=True,padx=self.toolbar_padding)
        self.update_save_folder_text()
    def build_files_area(self):
        self.files_frame = ctk.CTkFrame(self,width=self.files_width,height=self.files_height,corner_radius=0,fg_color=PANEL_COLOR)
        self.files_frame.place(x=self.left_x,y=self.content_top)
        self.files_frame.grid_propagate(False)
        self.files_hint = ctk.CTkLabel(
            self.files_frame,
            text="Select files or a folder, then click Send selected.\nClick a file in this list to remove it.",
            font=self.large_font,
            text_color=MUTED_TEXT_COLOR,
            justify="center"
        )
        self.showing = []
        for i in range(self.grid_rows * self.grid_columns):
            row = i // self.grid_columns
            column = i % self.grid_columns
            label = ctk.CTkButton(
                self.files_frame,
                width=self.button_width,
                height=self.button_height,
                corner_radius=8,
                border_width=3,
                border_color=PANEL_COLOR,
                fg_color=FILE_BUTTON_COLOR,
                hover_color=DANGER_COLOR,
                text_color=BUTTON_TEXT_COLOR,
                font=self.text_font
            )
            label.grid(row=row, column=column)
            label.grid_propagate(False)
            self.showing.append(label)
    def build_request_panel(self):
        self.request_frame = ctk.CTkFrame(self,width=self.right_width,height=self.files_height,corner_radius=10,fg_color=PANEL_COLOR)
        self.request_frame.pack_propagate(False)
        self.request_frame.place(x=self.right_x,y=self.content_top)
        self.request_title = ctk.CTkLabel(self.request_frame,text="Send requests will appear here.",font=self.bold_font,anchor="w")
        self.request_title.pack(fill="x",padx=self.padding,pady=(self.padding,0))
        self.request_content = ctk.CTkFrame(self.request_frame,fg_color="transparent")
        self.request_info = ctk.CTkLabel(
            self.request_content,
            text="",
            font=self.text_font,
            anchor="w",
            justify="left",
            wraplength=self.right_width - 4 * self.padding
        )
        self.request_files_box = ctk.CTkTextbox(self.request_content,font=self.text_font,wrap="none",state="disabled")
        button_row = ctk.CTkFrame(self.request_content,fg_color="transparent")
        self.accept_button = ctk.CTkButton(button_row,text="Accept",font=self.bold_font,fg_color=ACCENT_COLOR,hover_color=ACCENT_HOVER_COLOR,command=self.accept_request)
        self.deny_button = ctk.CTkButton(button_row,text="Deny",font=self.bold_font,fg_color=DANGER_COLOR,hover_color=DANGER_HOVER_COLOR,command=self.deny_request)
        button_row.pack(side="bottom",fill="x",pady=(self.padding,0))
        self.request_info.pack(side="top",fill="x",pady=(self.padding // 2,self.padding // 2))
        self.request_files_box.pack(fill="both",expand=True)
        self.accept_button.pack(side="left",expand=True,fill="x",padx=(0,self.padding // 2))
        self.deny_button.pack(side="left",expand=True,fill="x",padx=(self.padding // 2,0))
    def build_history_panel(self):
        self.history_frame = ctk.CTkFrame(self,width=self.files_width,height=self.bottom_height,corner_radius=10,fg_color=PANEL_COLOR)
        self.history_frame.pack_propagate(False)
        self.history_frame.place(x=self.left_x,y=self.bottom_y)
        self.history_title = ctk.CTkLabel(self.history_frame,text=f"Received from {self.peer_name} this session",font=self.bold_font,anchor="w")
        self.history_box = ctk.CTkTextbox(self.history_frame,font=self.text_font,wrap="none",state="disabled")
        self.history_title.pack(fill="x",padx=self.padding,pady=(self.padding // 2,0))
        self.history_box.pack(fill="both",expand=True,padx=self.padding,pady=self.padding // 2)
        self.history_panel_update()
    def build_downloads_panel(self):
        self.downloads_frame = ctk.CTkFrame(self,width=self.right_width,height=self.bottom_height,corner_radius=10,fg_color=PANEL_COLOR)
        self.downloads_frame.pack_propagate(False)
        self.downloads_frame.place(x=self.right_x,y=self.bottom_y)
        self.downloads_title = ctk.CTkLabel(self.downloads_frame,text="Downloading",font=self.bold_font,anchor="w")
        self.downloads_idle_label = ctk.CTkLabel(self.downloads_frame,text="Nothing is downloading.",font=self.text_font,text_color=MUTED_TEXT_COLOR,anchor="w")
        self.download_row = ctk.CTkFrame(self.downloads_frame,fg_color="transparent")
        icon_text = "" if self.save_icon else "SAVE"
        self.download_icon_label = ctk.CTkLabel(self.download_row,text=icon_text,image=self.save_icon,font=self.bold_font)
        self.download_name_label = ctk.CTkLabel(self.download_row,text="",font=self.text_font,anchor="w")
        self.download_progress_bar = ctk.CTkProgressBar(self.download_row,progress_color=DOWNLOAD_COLOR)
        self.download_percent_label = ctk.CTkLabel(self.download_row,text="0%",font=self.bold_font)
        self.download_row.grid_columnconfigure(1,weight=1)
        self.download_icon_label.grid(row=0,column=0,rowspan=2,padx=(0,self.padding))
        self.download_name_label.grid(row=0,column=1,sticky="ew")
        self.download_progress_bar.grid(row=1,column=1,sticky="ew")
        self.download_percent_label.grid(row=0,column=2,rowspan=2,padx=(self.padding,0))
        self.downloads_title.pack(fill="x",padx=self.padding,pady=(self.padding // 2,0))
        self.downloads_idle_label.pack(fill="x",padx=self.padding,pady=self.padding)
        self.pending_box = ctk.CTkTextbox(
            self.downloads_frame, height=1, font=self.text_font,
            fg_color="transparent", text_color=MUTED_TEXT_COLOR,
            wrap="word", state="disabled"
        )

    def refresh_pending_downloads(self):
        if not self.pending_downloads or not self.is_downloading:
            self.pending_box.pack_forget()
            return
        lines = [
            f"Pending download: {item['name']} ({item['size_text']})"
            for item in self.pending_downloads
        ]
        self.set_textbox_text(self.pending_box, "\n".join(lines))
        self.pending_box.pack(fill="both", expand=True, padx=self.padding, pady=(0,4))

    def build_name_frame(self):
        self.name_frame = ctk.CTkFrame(self,width=self.name_frame_width,height=self.name_frame_height,corner_radius=12,border_width=2)
        self.name_frame.pack_propagate(False)
        title = ctk.CTkLabel(self.name_frame,text="Name this send",font=self.title_font)
        self.name_summary = ctk.CTkLabel(self.name_frame,text="",font=self.text_font,text_color=MUTED_TEXT_COLOR)
        self.name_entry = ctk.CTkEntry(self.name_frame,width=self.name_frame_width - 4 * self.padding,font=self.text_font)
        button_row = ctk.CTkFrame(self.name_frame,fg_color="transparent")
        send_button = ctk.CTkButton(button_row,text="Send",font=self.bold_font,fg_color=ACCENT_COLOR,hover_color=ACCENT_HOVER_COLOR,command=self.confirm_send)
        cancel_button = ctk.CTkButton(button_row,text="Cancel",font=self.bold_font,fg_color="transparent",border_width=2,text_color=BUTTON_TEXT_COLOR,command=self.close_name_frame)
        self.name_entry.bind("<Return>",self.confirm_send)
        title.pack(pady=(self.padding,0))
        self.name_summary.pack()
        self.name_entry.pack(pady=self.padding)
        button_row.pack()
        send_button.pack(side="left",padx=self.padding // 2)
        cancel_button.pack(side="left",padx=self.padding // 2)
    def visualization(self):
        self.refresh_display_buttons()
    def refresh_display_buttons(self, max_name_length=None, max_columns=None, max_rows=None):
        """
        Refreshes the buttons inside of the display frame, removes any unnecessary buttons. 

        Args:
            max_name_length (int): if needed, shorten the name's length to this amount
            max_columns (int): max columns for the buttons
            max_rows (int): max rows for the buttons
        """
        if max_name_length is None:
            max_name_length = self.max_name_length
        if max_columns is None:
            max_columns = self.grid_columns
        if max_rows is None:
            max_rows = self.grid_rows
        self.max_columns = max_columns
        self.max_rows = max_rows
        paths = sorted(self.selected_paths)
        start = self.files_bar_value * max_columns
        end = start + max_rows * max_columns
        self.files_row_length = max(0,len(paths) // max_columns - max_rows + 1)
        current_paths = paths[start:end]
        for i, label in enumerate(self.showing):
            if i < len(current_paths):
                name = self.shorten_name(os.path.split(current_paths[i])[1],max_name_length)
                icon = self.get_file_icon(current_paths[i])
                label.configure(text=name,image=icon,compound="left",command=lambda path =current_paths[i]: self.delete_path(path))
                label.grid()
            else:
                label.grid_remove()
        self.update_files_hint()
    def update_files_hint(self):
        if self.selected_paths:
            self.files_hint.place_forget()
        else:
            self.files_hint.place(relx=0.5,rely=0.5,anchor="center")
    def history_panel_update(self):
        if self.received_history:
            text = "\n".join(self.received_history)
        else:
            text = "Files you receive will appear here."
        self.set_textbox_text(self.history_box,text)
    def add_to_history(self,name,size_text):
        received_time = time.strftime("%H:%M")
        self.received_history.insert(0,f"{received_time}   {name}   ({size_text})")
        del self.received_history[HISTORY_MAX_ENTRIES:]
        self.history_panel_update()
    def select_files(self,paths):
        """
        Adds paths to the selected_paths list not including duplicates. Keeps full path. Refreshes buttonlist afterwards.

        Args:
            paths (List<str>): list of paths to be added
        """
        for path in paths:
            if path in self.selected_paths:
                continue
            self.selected_paths.append(path.name)
        self.refresh_display_buttons()
    def select_folder(self,path): #add a exception for permission error
        """
        Adds folder path to the selected_paths list not including duplicates. Keeps full path. Refreshes buttonlist afterwards.

        Args:
            path (str): folder path
        """
        if not path or path in self.selected_paths:
            return
        self.selected_paths.append(path)
        self.refresh_display_buttons()
    def open_name_frame(self):
        if not self.selected_paths:
            self.set_status("Select files or a folder first.")
            return
        self.pending_send_paths = self.selected_paths.copy()
        self.default_send_name = "Send #" + str(self.ft.send_id(get=True))
        self.name_summary.configure(text=f"{len(self.pending_send_paths)} item(s) selected")
        self.name_entry.delete(0,"end")
        self.name_entry.insert(0,self.default_send_name)
        self.name_entry.select_range(0,"end")
        self.name_frame.place(x=self.name_frame_x,y=self.name_frame_y)
        self.name_frame.lift()
        self.name_entry.focus_set()
    def close_name_frame(self):
        self.name_frame.place_forget()
    def confirm_send(self,event=None):
        name = self.name_entry.get().strip()
        if not name:
            name = self.default_send_name
        self.send(self.pending_send_paths,name)
    def send(self,paths,name):
        self.ft.file_send_request(paths,name)
        self.ft.send_id(add=True)
        self.close_name_frame()
        self.set_status(f"Request sent: {name}")
    def set_status(self,text):
        if self.status_job is not None:
            self.after_cancel(self.status_job)
        self.status_label.configure(text=text)
        self.status_job = self.after(STATUS_CLEAR_MS,self.clear_status)
    def clear_status(self):
        self.status_label.configure(text="")
        self.status_job = None
    def start_download_display(self):
        if self.is_downloading or not self.pending_downloads:
            return
        self.active_download = self.pending_downloads.popleft()
        self.is_downloading = True
        self.download_name_label.configure(text=self.active_download["name"])
        self.download_progress_bar.set(0)
        self.download_percent_label.configure(text="0%")
        self.downloads_idle_label.pack_forget()
        self.download_row.pack(fill="x",padx=self.padding,pady=(0,4))
        self.refresh_pending_downloads()
        self.download_job = self.after(0,self.update_download_progress)
    def update_download_progress(self):
        if not self.is_downloading:
            return
        total_size = self.active_download["byte_size"]
        # The sender may already have started the next download between UI updates.
        received = self.ft.total_received - self.active_download["start_byte"]
        if total_size > 0:
            percent = min(100,int(received * 100 / total_size))
        else:
            percent = 100
        self.download_progress_bar.set(percent / 100)
        self.download_percent_label.configure(text=f"{percent}%")
        if percent >= 100:
            self.finish_download()
        else:
            self.download_job = self.after(DOWNLOAD_REFRESH_MS,self.update_download_progress)
    def finish_download(self):
        name = self.active_download["name"]
        size_text = self.active_download["size_text"]
        self.is_downloading = False
        self.active_download = None
        self.download_job = None
        self.pending_box.pack_forget()
        self.download_row.pack_forget()
        self.downloads_idle_label.pack(fill="x",padx=self.padding,pady=self.padding)
        self.add_to_history(name,size_text)
        self.set_status(f"Received: {name}")
        self.start_download_display()
    @staticmethod
    def send_worker(ft, stop):
        # Keep this worker tied to one session, even if a new peer connects.
        while not stop.is_set():
            transfer = ft.transfer_queue.get()
            if transfer is None or stop.is_set():
                return
            try:
                ft.send_chosen(*transfer)
            except Exception as e:
                print(f"Sending error: {e}")

    def reset(self):
        """Return to discovery without creating another window or mainloop."""
        for job in (self.download_job, self.status_job):
            if job is not None:
                self.after_cancel(job)

        old = self.network
        self.stop_sender.set()
        self.ft.transfer_queue.put(None)  # Wake a sender waiting for work.
        old.searching = old.discovering = False
        try:
            old.conn.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass  # The peer may already have closed the connection.
        old.conn.close()
        if hasattr(old, "tcp_sock"):
            old.tcp_sock.close()
        try:
            self.ft.finish_file()
        except OSError as error:
            print(f"Could not close partial download: {error}")

        if self.is_setup_done:
            for frame in (self.toolbar, self.files_frame, self.request_frame,
                          self.history_frame, self.downloads_frame, self.name_frame):
                frame.destroy()
        for button in self.discoverd_addr_btns_with_addr.values():
            button.destroy()

        # Keep custom ports, but discard the previous peer's queues and keys.
        self.network = type(old)(old.port, old.find_port)
        self.ft = type(self.ft)(self.network)
        self.init_session()
        self.network.setup_ft_app(self.ft, self)
        if self.discovery_progress is None:
            self.discovery_frame.destroy()
            self.setup_discovery_ui()
        else:
            self.update_discovery_hint()
            self.discovery_frame.pack()
            self.discovery_progress.start()

        if hasattr(old, "udp_sock"):
            try:
                # Wake the old discovery thread if it is blocked in recvfrom.
                old.udp_sock.sendto(b"", ("127.0.0.1", old.find_port))
            except OSError:
                pass
            # The broadcast thread sleeps for one second between sends.
            self.after(1100, self.restart_discovery, old.udp_sock)
        else:
            self.network.discover()

    def restart_discovery(self, old_socket):
        old_socket.close()
        self.network.discover()

    def reinit_request_frame(self):
        self.request_content.pack_forget()
        self.request_title.configure(text="Send requests will appear here.")
    def file_send_request_ui(self,data):
        '''
        Receive a request to send a file along with the option
        '''
        size = data['size']
        file_sizes = data['files']
        name = data['name']
        self.current_request = data
        self.request_title.configure(text="Want to receive this?")
        self.request_info.configure(text=f"Message from sender: {name}\nTotal size: {size}\nList of files included:")
        file_list = "\n".join(f"{key} : {value}" for key,value in file_sizes.items())
        self.set_textbox_text(self.request_files_box,file_list)
        self.request_content.pack(fill="both",expand=True,padx=self.padding,pady=self.padding)
        self.no_request=False
    def accept_request(self):
        self.send_request_decision(True,size=self.current_request['byte_size'])
    def deny_request(self):
        self.send_request_decision(False)
    def send_request_decision(self,decision,size=None):
        '''
        Send to the sender your decision
        '''
        if decision:
            # Each accepted download starts where the previous one ends.
            previous = self.pending_downloads[-1] if self.pending_downloads else self.active_download
            if previous is None:
                start_byte = self.ft.total_received
            else:
                start_byte = previous["start_byte"] + previous["byte_size"]
            self.pending_downloads.append({
                "name":self.current_request['name'],
                "size_text":self.current_request['size'],
                "byte_size":size,
                "start_byte":start_byte
            })
            self.network.send_request_decision(True)
            self.refresh_pending_downloads()
        else:
            self.network.send_request_decision(False)
        self.no_request=True
        self.reinit_request_frame()
    def delete_selected(self):
        self.selected_paths = []
        self.visualization()
    def delete_path(self,path=None):
        self.selected_paths.remove(path)
        self.refresh_display_buttons()
    def open_file(self,path):
        if os.path.isdir(path):
            self.path=path
        elif os.path.isfile(path):
            os.startfile(path)
        else:
            print("file is corrupted")
    def choose_save_folder(self):
        """
        chooses where the files get saved
        """
        new_folder = filedialog.askdirectory()
        if new_folder:
            self.save_folder = new_folder
            self.ft.save_folder = self.save_folder
            self.update_save_folder_text()
    def update_save_folder_text(self):
        short_path = self.shorten_path(self.save_folder,self.save_path_max_length)
        self.select_saved_folder_button.configure(text=f"Save to: {short_path}")
    #misc functions
    def set_textbox_text(self,textbox,text):
        textbox.configure(state="normal")
        textbox.delete("1.0","end")
        textbox.insert("1.0",text)
        textbox.configure(state="disabled")
    def shorten_path(self,path,max_length):
        if len(path) <= max_length:
            return path
        return "..." + path[-(max_length - 3):]
    def shorten_name(self,name,max_name_length):
        extension = os.path.splitext(name)[1]
        if len(name) > max_name_length:
            if len(extension) > 4:
                extension = extension[-4:]
            name = name[:max_name_length - len(extension) - 2] + ".." + extension
        return name
