import customtkinter as ctk
from PIL import Image
import queue
from tkinter import filedialog
import os
class App(ctk.CTk):
    def __init__(self,network,ft):
        super().__init__()
        #gui main
        self.title = "Transferr"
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
        self.back_btn_image= ctk.CTkImage(light_image=Image.open("back_btn_image.png"),dark_image=Image.open("back_btn_image.png"),size=(50,50))
        self.frame = ctk.CTkFrame(self,width = 900,height=800)
        self.files_frame = ctk.CTkScrollableFrame(self,width = 450,height=700)
        self.selected_files_frame = ctk.CTkScrollableFrame(self,width = 450,height=700)
        self.selected_files_frame_label = ctk.CTkLabel(self.selected_files_frame,width = 50,height=50,text="Right click file to add here.")
        self.connect_button = ctk.CTkButton(self,text="Connect",command=lambda: self.setup())
        self.back_button = ctk.CTkButton(self.frame,width=10,text="",image=self.back_btn_image,command=self.back)
        self.select_saved_folder_button = ctk.CTkButton(self.frame,width=10,text=f"Current saved folder: {self.save_folder}",command=self.choose_save_folder)
        self.password_entry = ctk.CTkEntry(self,placeholder_text="Enter password: ")
        self.password_entry.bind("<Return>", self.submit_password)
        #gui displaying
        self.connect_button.pack()
        #init vars
        self.guess = False
        self.labels = []
        self.path = os.path.abspath(os.sep)
        self.showing = []
        self.selected_files = []
        #queues
        self.ft = ft
        self.network = network
        self.check_queue()

    def submit_password(self,event):
        #when entered password, send ready up to others if host, if not then send answer to host
        password = self.password_entry.get() #add safety
        self.password_entry.pack_forget()
        self.network.send_pass(password)

    def check_queue(self):
        # queue for commands to manage ui through separate threads
        try:
            item = self.network.queue.get_nowait()
            command = item["command"]
            if command == "user_connected":
                info =  item["info"]
                l=ctk.CTkLabel(self,text=info)
                l.pack()
                self.after(3000,l.destroy)
            elif command == "password_handshake":
                self.setup()
            elif command == "ready_to_guess":
                self.password_entry.pack()
            elif command == "no_host":
                l = ctk.CTkLabel(self,text="No host found on this network. Hosting..")
                l.pack()
                self.after(3000,l.destroy)
            elif command == "search_for_connections":
                l = ctk.CTkLabel(self,text="Searching for connections..")
                l.pack()
                self.labels.append(l)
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
        self.files_frame.place(relx=0.25,rely=0.5,anchor="center")
        self.selected_files_frame.place(relx=0.75,rely=0.5,anchor="center")
        self.back_button.pack()
        #set up selected frame things (maybe change all setup things to here)
        self.selected_showing = []
        self.delete_selected_btn = ctk.CTkButton(self,command=self.del_selected,text='Delete selected')
        self.send_selected_btn = ctk.CTkButton(self,command=lambda path = self.selected_files: self.ft.send_chosen(path),text='Send selected')
        self.delete_selected_btn.pack()
        self.send_selected_btn.pack()
        self.select_saved_folder_button.pack()
        self.display_files_and_folders_in_folder()
    def display_files_and_folders_in_folder(self,max_name_length=20):
        self.max_name_length = max_name_length
        #refresh frame and check if can access files
        for l in self.showing:
            l.destroy()
        self.files_frame._parent_canvas.yview_moveto(0)
        count = False
        try:
            with os.scandir(self.path) as entries:
                for i,entry in enumerate(entries):
                    count=True
                    row = i//2
                    column = i % 2
                    path = entry.path
                    name = entry.name
                    extension = os.path.splitext(name)[1]
                    if len(name) > max_name_length:
                        if len(extension) > 4:
                            extension = extension[-4:]
                        name = name[:max_name_length - len(extension) - 2] + ".." + extension
                    if entry.is_dir():
                        l=ctk.CTkButton(self.files_frame,image=self.folder_image,text=name,width=225,height=80,command=lambda path = path: self.open_file(path))
                        l.bind("<Button-3>",lambda event, path = path,name=name: self.test_btn(path,name,True))
                        l.grid(row=row,column=column)
                        l.grid_propagate(False)
                        self.showing.append(l)
                    elif entry.is_file():
                        image = self.file_image#add for music symbol
                        if extension in ['.png','.jpg','.jpeg']:
                            image = self.picture_image
                        elif extension in ['.mp4','.mov','avi']:
                            image = self.video_image
                        elif extension in ['.py','.json','.js','.ts','.bat','.sql']:
                            image = self.script_image
                        l = ctk.CTkButton(self.files_frame,image=image,text=name,width=225,height=80,command=lambda path = path:self.open_file(path))
                        l.bind("<Button-3>",lambda event, path = path,name=name: self.test_btn(path,name,False))
                        l.grid(row=row,column=column)
                        l.grid_propagate(False)
                        self.showing.append(l)
        except PermissionError:
            l=ctk.CTkLabel(self.files_frame,text="Access denied for this folder.",width=225,height=80) #keep an eye for error maybe it doesnt return to same path or wtv]
            l.place(relx=0.4,rely=0.5)
            self.showing.append(l)
            return
        except FileNotFoundError:
            l=ctk.CTkLabel(self.files_frame,text="File not found",width=225,height=80) #keep an eye for error maybe it doesnt return to same path or wtv]
            l.place(relx=0.4,rely=0.5)
            self.showing.append(l)
            return
        if not count:
            l=ctk.CTkLabel(self.files_frame,text="Empty folder.",width=225,height=80)
            l.place(relx=0.4,rely=0.5)
            self.showing.append(l)
            
        #calculate grid for files and add ui and text for each file/folder
    def del_selected(self):
        for l in self.selected_showing:
            l.destroy()
        self.selected_showing.clear()
        self.selected_files_frame.update_idletasks()
        self.selected_files_frame._parent_canvas.yview_moveto(0)
        self.selected_files_frame_label.place(relx=0.5,rely=0.5)
    def test_btn(self,path,name,folder):
        if folder:
            l = ctk.CTkButton(self.selected_files_frame,image=self.folder_image,text=name,width=225,height=80,command=lambda path = path:self.open_file(path))
        else:
            l = ctk.CTkButton(self.selected_files_frame,image=self.file_image,text=name,width=225,height=80,command=lambda path = path:self.open_file(path))                
        l.bind("<Button-3>",lambda event, path = path, l=l: self.test_btn_remove(path,l))
        i = len(self.selected_showing)
        row = i // 2
        column = i % 2
        l.grid(row=row,column=column)
        l.grid_propagate(False)
        print(row,column)
        self.selected_files_frame_label.place_forget()
        self.selected_showing.append(l)
        self.selected_files.append(path)
    def test_btn_remove(self,path,l):
        l.destroy()
        self.selected_files.remove(path)
        self.selected_showing.remove(l)
        print(self.selected_files)
        self.refresh_selected()
    def refresh_selected(self):
        for l in self.selected_showing:
            l.grid_forget()
        for i,l in enumerate(self.selected_showing):
            row = i // 2
            column = i%2
            l.grid(row=row,column=column)

    def open_file(self,path):
        if os.path.isdir(path):
            self.path=path
            self.display_files_and_folders_in_folder()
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