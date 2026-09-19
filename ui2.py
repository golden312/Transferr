import customtkinter as ctk
import tkinter as tk
from PIL import Image
import queue
from tkinter import filedialog
import os
class App(ctk.CTk):
    def __init__(self,network,ft):
        super().__init__()
        #gui main
        self.title  = "Transferr"
        self.geometry("1000x1000")
        self.resizable(False,False)
        #first
        self.save_folder = os.path.join(os.path.abspath(os.sep),"Saved")
        #gui setup
        self.picture_image = ctk.CTkImage(light_image=Image.open("image_symbol.png"),dark_image=Image.open("image_symbol.png"),size=(40,40))
        self.video_image = ctk.CTkImage(light_image=Image.open("video_symbol.png"),dark_image=Image.open("video_symbol.png"),size=(40,40))
        self.script_image = ctk.CTkImage(light_image=Image.open("script_symbol.png"),dark_image=Image.open("script_symbol.png"),size=(40,40))
        self.folder_image = ctk.CTkImage(light_image=Image.open("folder_symbol.png"),dark_image=Image.open("folder_symbol.png"),size=(40,40))
        self.file_image = ctk.CTkImage(light_image=Image.open("file_symbol.png"),dark_image=Image.open("file_symbol.png"),size=(40,40))
        self.frame = ctk.CTkFrame(self,width = 1900,height=800)
        self.files_frame = ctk.CTkFrame(self,width = 900,height=700)
        self.connect_button = ctk.CTkButton(self,text="Connect",command=lambda: self.start_connection_debug())
        self.select_saved_folder_button = ctk.CTkButton(self.frame,width=10,text=f"Current saved folder: {self.save_folder}",command=self.choose_save_folder)
        self.password_entry = ctk.CTkEntry(self,placeholder_text="Enter password: ")
        self.password_entry.bind("<Return>", self.submit_password)
        self.bind("<Button-4>",self.on_scroll_up)
        self.bind("<Button-5>",self.on_scroll_down)
        #gui displaying
        self.connect_button.pack()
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
        #queues
        self.ft = ft
        self.network = network
        self.network.discover()
        self.check_queue()
    def start(self):
        self.mainloop()
        self.destroy()
    def start_connection(self):
        self.network.setup_connection()
    def start_connection_debug(self):
        self.network.connect_debug()
    def setup_connection_host(self):
        self.connected_host_frame = ctk.CTkFrame(self,width =1900,height=800)
        self.connected_host_grid = ctk.CTkFrame(self.connected_host_frame,width =1900,height=800)
        header = ctk.CTkLabel(self.connected_host_frame,width=1000,text="Searching for connections: ",font=("Arial",72))
        #grid
        header.pack()
        self.connected_host_grid.pack()
        self.connected_host_frame.pack()
    def add_user_to_connected_frame(self,user):
        #width and height
        ctk.CTkButton(self.connected_host_grid,text=user,width=200,height=100).grid()
    def setup_connection_connected(self):
        pass
    def on_scroll_up(self, event):
        widget = self.winfo_containing(
            event.x_root,
            event.y_root
        )
        # print(widget)
        while widget:
            if widget == self.files_frame:
                if self.files_bar_value < self.files_row_length:
                    self.files_bar_value += 1
                    self.visualization()
                return
            widget = widget.master
    def on_scroll_down(self,event):
        widget = self.winfo_containing(
            event.x_root,
            event.y_root
        )
        # print(widget)
        while widget:
            if widget == self.files_frame:
                if self.files_bar_value > 0:
                    self.files_bar_value -= 1
                    self.visualization()
                return
            widget = widget.master
    def submit_password(self,event):
        #when entered pui.pyassword, send ready up to others if host, if not then send answer to host
        password = self.password_entry.get() #add safety
        self.password_entry.pack_forget()
        self.network.send_pass(password)
    def check_queue(self):
        # queue for commands to manage ui through separate threads
        try:
            item = self.network.queue.get_nowait()
            command = item["command"]
            if command == "setup_connection_host":
                self.setup_connection_host()
            elif command == "user_connected":
                user = item["info"]
                self.add_user_to_connected_frame(user)
            elif command == "setup_connection_connected":
                self.setup_connection_connected()
            elif command == "password_handshake":
                self.setup()
            elif command == "ready_to_guess":
                self.password_entry.pack()
            elif command == "hosting":
                l = ctk.CTkLabel(self,text="No host found on this network. Hosting..")
                l.pack()
                self.after(3000,l.destroy)
            elif command == "search_for_connections":
                self.setup_host()
            elif command == "destroy_connect_btn":
                self.connect_button.destroy()
            elif command == "setup":
                self.setup()
            elif command == "setup_password":
                self.password_entry.pack()
        except queue.Empty:
            pass
        self.after(10,self.check_queue)
        
    def setup(self):
        #remove past labels and place needed ui and show files
        for l in self.labels:
            l.destroy()
        self.frame.pack()
        self.files_frame.place(relx=0.5,rely=0.6,anchor="center")
        self.files_frame.grid_propagate(False)
        #set up selected frame things (maybe change all setup things to here)
        self.selected_showing = []
        self.delete_selected_btn = ctk.CTkButton(self,command=self.delete_selected,text='Delete selected')
        self.send_selected_btn = ctk.CTkButton(self,command=lambda path = self.selected_paths: self.ft.send_chosen(path),text='Send selected')
        self.delete_selected_btn.pack()
        self.send_selected_btn.pack()
        self.select_saved_folder_button.pack()
        self.showing = []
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
                height=70,
                bg_color="blue"
            )
            label.grid(row=row, column=column)
            label.grid_propagate(False)
            self.showing.append(label)
            self.display()
    def visualization(self):    
        self.display()
    def display(self, max_name_length=30, max_columns=4, max_rows=10):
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
    def select_files(self,paths):
        for path in paths:
            if path in self.selected_paths:
                continue
            self.selected_paths.append(path.name)
        self.display()
    def select_folder(self,path): #add a exception for permission error
        if not path or path in self.selected_paths:
            return
        self.selected_paths.append(path)
        self.display()
    def selected_files_update(self):
        self.display()
    def delete_selected(self):
        self.selected_paths = []
        self.visualization()
    def delete_path(self,path=None):
        self.selected_paths.remove(path)
        self.selected_files_update()
    def open_file(self,path):
        if os.path.isdir(path):
            self.path=path
            # self.display_files_and_folders_in_folder()
        elif os.path.isfile(path):
            os.startfile(path)
        else:
            print("file is corrupted")
    def back(self):
        self.path = os.path.dirname(self.path)
        self.display_files_and_folders_in_folder()
    def choose_save_folder(self):
        self.save_folder = filedialog.askdirectory()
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