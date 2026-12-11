import customtkinter as ctk
import tkinter as tk
from PIL import Image
import queue
from tkinter import filedialog
import os
import threading
class App(ctk.CTk):
    def __init__(self,network,ft):
        super().__init__()
        #gui main
        self.title("Transfer Window")
        self.geometry("1280x1000")
        self.resizable(False,False)
        #first
        self.save_folder = os.path.join(os.path.abspath(os.sep),"Saved")
        #gui setup
        # self.picture_image = ctk.CTkImage(light_image=Image.open("Images/image_symbol.png"),dark_image=Image.open("Images/image_symbol.png"),size=(40,40))
        # self.video_image = ctk.CTkImage(light_image=Image.open("Images/video_symbol.png"),dark_image=Image.open("Images/video_symbol.png"),size=(40,40))
        # self.script_image = ctk.CTkImage(light_image=Image.open("Images/script_symbol.png"),dark_image=Image.open("Images/script_symbol.png"),size=(40,40))
        # self.folder_image = ctk.CTkImage(light_image=Image.open("Images/folder_symbol.png"),dark_image=Image.open("Images/folder_symbol.png"),size=(40,40))
        # self.file_image = ctk.CTkImage(light_image=Image.open("Images/file_symbol.png"),dark_image=Image.open("Images/file_symbol.png"),size=(40,40))
        self.frame = ctk.CTkFrame(self,width = 1900,height=800)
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
        self.discovery_frame = ctk.CTkFrame(self,width =1900,height=800)
        self.discovery_frame_grid = ctk.CTkFrame(self.discovery_frame,width =1900,height=800)
        header = ctk.CTkLabel(self.discovery_frame,width=1000,text="Searching for connections: ",font=("Arial",48))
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
        #width and height should be relative
        l = ctk.CTkButton(self.discovery_frame_grid,text=name,width=200,height=100)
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
                self.sent_file_ui(self.ft.size,receiving=True,name=item["name"])
            elif command == "sent_file_ui_sent":
                self.sent_file_ui(self.ft.send_size,receiving=False,name=item["name"])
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
        self.files_frame = ctk.CTkFrame(self,width = 600,height=500)
        self.files_frame.place(relx=0.33,rely=0.45,anchor="center")
        #request frame set up
        self.request_frame = ctk.CTkScrollableFrame(self,width = 400,height=490)
        self.request_frame.place(relx=.93,rely=.45,anchor="e")
        ctk.CTkLabel(self.request_frame,text="Send requests will appear here.").pack()
        self.files_frame.grid_propagate(False)
        #History panel
        self.history_frame = ctk.CTkFrame(self,width=1050,height=150,bg_color='blue')
        self.history_frame.place(relx=0.1,rely=.74)
        ctk.CTkLabel(self.history_frame,text="Transfer history will appear here.")
        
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
        max_rows=10
        max_columns=4
        for i in range(max_rows * max_columns):
            row = i // max_columns
            column = i % max_columns
            label = ctk.CTkButton(
                self.files_frame,
                width=225,
                height=50,
                bg_color="blue"
            )
            label.grid(row=row, column=column)
            label.grid_propagate(False)
            self.showing.append(label)
            self.refresh_display_buttons()
    def visualization(self):
        self.refresh_display_buttons()
    def refresh_display_buttons(self, max_name_length=30, max_columns=4, max_rows=10):
        """
        Refreshes the buttons inside of the display frame, removes any unnecessary buttons. 

        Args:
            max_name_length (int): if needed, shorten the name's length to this amount
            max_columns (int): max columns for the buttons
            max_rows (int): max rows for the buttons
        """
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
        window.geometry("500x400")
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
        window.geometry("500x400") 
        window.title(name)
        progress_bar = ctk.CTkProgressBar(window)
        progress_bar.set(0)
        progress_bar_label = ctk.CTkLabel(window,text=f"Downloading files. 0% done. " if receiving else f"Sending files. 0% done")
        progress_bar_label.pack()
        progress_bar.pack()
        def change_ui_receiving():
            value = round(self.ft.total_received/size * 100)
            print(value)
            progress_bar.set(value/100)
            progress_bar_label.configure(text=f"Downloading files. {value}% done.")
            if not window.winfo_exists() or value >= 100:
                window.destroy()
                return 
            self.after(10,change_ui_receiving)
        def change_ui_sending():
            value = round(self.ft.total_sent/size * 100)
            print(value)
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