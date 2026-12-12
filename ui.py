import customtkinter as ctk
import tkinter as tk
from PIL import Image
import queue
from tkinter import filedialog
import os
import threading

ctk.set_widget_scaling(1.0)
ctk.set_window_scaling(1.0)

WINDOW_WIDTH_FRACTION = 0.9
WINDOW_HEIGHT_FRACTION = 0.85
PADDING_DIVISOR = 60
HISTORY_HEIGHT_DIVISOR = 7
RIGHT_COLUMN_DIVISOR = 3
GRID_COLUMNS = 4
GRID_ROWS = 10
HEADER_BUTTON_COUNT = 5
HEADER_BUTTON_HEIGHT = 28
CHARACTER_WIDTH = 9
POPUP_WIDTH_DIVISOR = 3
POPUP_HEIGHT_DIVISOR = 3
DISCOVERY_FONT_DIVISOR = 20
DISCOVERY_BUTTON_WIDTH_DIVISOR = 6
DISCOVERY_BUTTON_HEIGHT_DIVISOR = 10


class App(ctk.CTk):
    def __init__(self,network,ft):
        super().__init__()
        self.compute_layout()
        #gui main
        self.title("Transfer Window")
        self.geometry(self.window_geometry)
        self.resizable(False,False)
        #first
        self.save_folder = os.path.join(os.path.abspath(os.sep),"Saved")
        #gui setup
        # self.picture_image = ctk.CTkImage(light_image=Image.open("Images/image_symbol.png"),dark_image=Image.open("Images/image_symbol.png"),size=(40,40))
        # self.video_image = ctk.CTkImage(light_image=Image.open("Images/video_symbol.png"),dark_image=Image.open("Images/video_symbol.png"),size=(40,40))
        # self.script_image = ctk.CTkImage(light_image=Image.open("Images/script_symbol.png"),dark_image=Image.open("Images/script_symbol.png"),size=(40,40))
        # self.folder_image = ctk.CTkImage(light_image=Image.open("Images/folder_symbol.png"),dark_image=Image.open("Images/folder_symbol.png"),size=(40,40))
        # self.file_image = ctk.CTkImage(light_image=Image.open("Images/file_symbol.png"),dark_image=Image.open("Images/file_symbol.png"),size=(40,40))
        self.frame = ctk.CTkFrame(self,width=self.window_width,height=self.window_height)
        self.select_saved_folder_button = ctk.CTkButton(self.frame,width=10,text=f"Current saved folder: {self.save_folder}",command=self.choose_save_folder)
        self.bind("<Button-4>",self.on_scroll_up)
        self.bind("<Button-5>",self.on_scroll_down)
        
        #gui displaying
        #init vars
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
        #queues
        self.ft = ft
        self.network = network
        self.request_queue = queue.Queue()

        self.no_request = True
        self.check_queue()
        self.check_request_queue()
    def compute_layout(self):
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        self.window_width = int(screen_width * WINDOW_WIDTH_FRACTION)
        self.window_height = int(screen_height * WINDOW_HEIGHT_FRACTION)
        offset_x = (screen_width - self.window_width) // 2
        offset_y = (screen_height - self.window_height) // 2
        self.window_geometry = f"{self.window_width}x{self.window_height}+{offset_x}+{offset_y}"

        self.padding = self.window_height // PADDING_DIVISOR
        self.header_height = HEADER_BUTTON_COUNT * HEADER_BUTTON_HEIGHT
        self.content_top = self.header_height + self.padding

        estimated_bottom_height = self.window_height // HISTORY_HEIGHT_DIVISOR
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
        self.max_name_length = self.button_width // CHARACTER_WIDTH

        self.popup_width = self.window_width // POPUP_WIDTH_DIVISOR
        self.popup_height = self.window_height // POPUP_HEIGHT_DIVISOR
        self.popup_geometry = f"{self.popup_width}x{self.popup_height}"

        self.discovery_font_size = self.window_height // DISCOVERY_FONT_DIVISOR
        self.discovery_button_width = self.window_width // DISCOVERY_BUTTON_WIDTH_DIVISOR
        self.discovery_button_height = self.window_height // DISCOVERY_BUTTON_HEIGHT_DIVISOR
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
        self.discovery_frame = ctk.CTkFrame(self,width=self.window_width,height=self.window_height)
        self.discovery_frame_grid = ctk.CTkFrame(self.discovery_frame,width=self.window_width,height=self.window_height)
        header = ctk.CTkLabel(self.discovery_frame,width=self.window_width,text="Searching for connections: ",font=("Arial",self.discovery_font_size))
        #grid
        header.pack()
        self.discovery_frame.pack()
        self.discovery_frame_grid.pack()
    def add_user_to_connected_frame(self,addr,name):
        """
        Adds a user to the discovery frame with the given address.
        Adds the button and address to a list to track them.

        Args:
            addr (str): address given.
        """
        l = ctk.CTkButton(self.discovery_frame_grid,text=name,width=self.discovery_button_width,height=self.discovery_button_height)
        l.configure(command = lambda addr2 = addr, label = l: self.connect_with_addr(addr2,label,name))
        l.grid()
        self.discoverd_addr_btns_with_addr[addr] = l
    def connect_with_addr(self,addr,l,name):
        l.configure(text=f"Requesting to connect to {name}...",command=None)
        self.network.send_connection_request(addr)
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
        if self.no_request and self.request_queue.qsize() > 0:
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
                        l.configure(text=f"{name} would like to pair. Click to pair.",command=lambda addr2 = addr: self.network.accept_connection(addr2))
            elif command == "stop_discovery":
                addr = item["addr"]
                addresses = []
                for addr1,l in self.discoverd_addr_btns_with_addr.items():
                    if addr1 == addr:
                        l.destroy()
                        addresses.append(addr)
                for addr in addresses:
                    del self.discoverd_addr_btns_with_addr[addr]
            elif command == "disconnected":
                print("Disconnected: ", item.get("reason"))
            elif command == "start_file_selection":
                threading.Thread(target=self.ft.send_check,daemon=True).start()
                self.setup()
            # elif command == "received_file_send_request":
            #     data = item['data']
            #     print(data)
               
            #     self.file_send_request_ui(size,file_sizes,byte_size,name)
            elif command == "sent_file_ui":
                self.sent_file_ui(self.ft.size,receiving=True,name=item.get("name","Transfer"))
            elif command == "sent_file_ui_sent":
                self.sent_file_ui(self.ft.send_size,receiving=False,name=item.get("name","Transfer"))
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
        self.frame.pack()
        self.files_frame = ctk.CTkFrame(self,width=self.files_width,height=self.files_height)
        self.files_frame.place(x=self.left_x,y=self.content_top)
        #request frame set up
        self.request_container = ctk.CTkFrame(self,width=self.right_width,height=self.files_height)
        self.request_container.pack_propagate(False)
        self.request_container.place(x=self.right_x,y=self.content_top)
        self.request_frame = ctk.CTkScrollableFrame(self.request_container)
        self.request_frame.pack(fill="both",expand=True)
        ctk.CTkLabel(self.request_frame,text="Send requests will appear here.").pack()
        self.files_frame.grid_propagate(False)
        #History panel
        self.history_frame = ctk.CTkFrame(self,width=self.files_width,height=self.bottom_height,bg_color='blue')
        self.history_frame.place(x=self.left_x,y=self.bottom_y)
        ctk.CTkLabel(self.history_frame,text="Transfer history will appear here.")
        self.pending_sends_frame = ctk.CTkFrame(self,width=self.right_width,height=self.bottom_height)
        self.pending_sends_frame.pack_propagate(False)
        self.pending_sends_frame.place(x=self.right_x,y=self.bottom_y)
        ctk.CTkLabel(self.pending_sends_frame,text="Pending sends will appear here.").pack()
        
        #set up selected frame things (maybe change all setup things to here)
        self.selected_showing = []
        self.delete_selected_btn = ctk.CTkButton(self,command=self.delete_selected,text='Delete selected')
        self.send_selected_btn = ctk.CTkButton(self,command= lambda paths = self.selected_paths: self.name_window(paths),text='Send selected') 
        self.delete_selected_btn.pack()
        self.send_selected_btn.pack()
        self.select_saved_folder_button.pack()
        self.showing = []
        #set up file request pop up
        #new gui
        self.select_files_btn = ctk.CTkButton(self,command = lambda: self.select_files(tk.filedialog.askopenfiles(title="Select files to send: ")),text="Select files: ")
        self.select_files_btn.pack()
        self.select_files_btn = ctk.CTkButton(self,command = lambda: self.select_folder(tk.filedialog.askdirectory(title="Select folder to send: ")),text="Select folder: ")
        self.select_files_btn.pack()
        for i in range(self.grid_rows * self.grid_columns):
            row = i // self.grid_columns
            column = i % self.grid_columns
            label = ctk.CTkButton(
                self.files_frame,
                width=self.button_width,
                height=self.button_height,
                bg_color="blue"
            )
            label.grid(row=row, column=column)
            label.grid_propagate(False)
            self.showing.append(label)
            self.refresh_display_buttons()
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
                label.configure(text=name,command=lambda path =current_paths[i]: self.delete_path(path))
                label.grid()
            else:
                label.grid_remove()
    def history_panel_update():
        '''
        History panel shows the last 5 sends and receives
        '''
        pass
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
    def name_window(self,paths):
        window = ctk.CTkToplevel(self)
        window.geometry(self.popup_geometry)
        id = self.ft.send_id(get=True)
        nameEntry = ctk.CTkEntry(window, placeholder_text = "Name: Send #" + str(id))
        nameEntry.pack()
        paths = paths.copy()
        ctk.CTkButton(window,command=lambda paths = paths, name = nameEntry.get() or "Send #" + str(id): self.send(paths,name,window),text='Send').pack()
    def send(self,paths,name,window):
        self.ft.file_send_request(paths,name)
        self.ft.send_id(add=True)
        window.destroy()
    def sent_file_ui(self,size,receiving=False,name="Transfer Window"):
        window = ctk.CTkToplevel(self)
        window.geometry(self.popup_geometry)
        window.title(name)
        progress_bar = ctk.CTkProgressBar(window)
        progress_bar.set(0)
        progress_bar_label = ctk.CTkLabel(window,text=f"Downloading files. 0% done. " if receiving else f"Sending files. 0% done")
        progress_bar_label.pack()
        progress_bar.pack()
        def change_ui_receiving():
            value = round(self.ft.total_received/size * 100)
            progress_bar.set(value/100)
            progress_bar_label.configure(text=f"Downloading files. {value}% done.")
            if not window.winfo_exists() or value >= 100:
                window.destroy()
                return 
            self.after(10,change_ui_receiving)
        def change_ui_sending():
            value = round(self.ft.total_sent/size * 100)
            progress_bar.set(value/100)
            progress_bar_label.configure(text=f"Sending files. {value}% done.")
            if not window.winfo_exists() or value >= 100:
                window.destroy()
                return
            self.after(10,change_ui_sending)
        if receiving:
            change_ui_receiving()
        else:
            change_ui_sending()


    def reinit_request_frame(self):
        for widget in self.request_frame.winfo_children():
            widget.destroy()
        ctk.CTkLabel(self.request_frame,text="Send requests will appear here.")
    def file_send_request_ui(self,data):
        '''
        Receive a request to send a file along with the option
        '''
        size = data['size']
        file_sizes = data['files']
        byte_size = data['byte_size']
        name = data['name']
        f = self.request_frame
        for widget in f.winfo_children():
            widget.destroy()
        self.request_labels=[]
        c = self.request_labels
        c.append(ctk.CTkLabel(f,text=f"Want to receive this?").pack())
        c.append(ctk.CTkLabel(f,text=f"File name: {name}").pack())
        c.append(ctk.CTkLabel(f,text=f"Total size: {size}").pack())
        c.append(ctk.CTkLabel(f,text="List of files included: ").pack())
        #TODO might have to change these to less widgets if it gets too laggy
        c.append([ctk.CTkLabel(f,text=f"{key} : {value}").pack() for key,value in file_sizes.items()])
        c.append(ctk.CTkButton(f,text="Click to accept.",command=lambda: self.send_request_decision(True,size=byte_size)).pack())
        c.append(ctk.CTkButton(f,text="Click to deny.",command=lambda: self.send_request_decision(False)).pack())
        self.no_request=False

        
    def send_request_decision(self,decision,size=None):
        '''
        Send to the sender your decision
        '''
        if decision:
            self.ft.total_received = 0
            self.ft.size = size
            self.network.send_request_decision(True)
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
            self.select_saved_folder_button.configure(text = f"Save folder is: {self.save_folder}")
    #misc functions
    def shorten_name(self,name,max_name_length):
        extension = os.path.splitext(name)[1]
        if len(name) > max_name_length:
            if len(extension) > 4:
                extension = extension[-4:]
            name = name[:max_name_length - len(extension) - 2] + ".." + extension
        return name