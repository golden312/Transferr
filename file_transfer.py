import os,threading,queue

class FileTransfer:
    def __init__(self,network):
        self.network = network
        self.queue = network.transfer_queue
        self.send_queue = queue.Queue()
        self.save_folder = "C:\Saved" #change with ui
        self.current_receive_size = 0
        self.total_received = 0
        self.total_sent = 0
        threading.Thread(target=self.process_queue,daemon=False).start()
        
    def process_queue(self):
        """
        Processes queues put in from the App class. What gets put in a queue is:
        {"command":x (capital), "info":y} where "info" isn't always needed
        """
        while True:
            event = self.queue.get()
            command = event["command"]
            if command == "file_start": 
                info = event["info"]
                size = info["size"]
                file_name = info["file_name"]
                self.receive_data(file_name,size)

    def get_total_size(self,paths):
        file_sizes = {}
        total = 0
        for path in paths:
            if os.path.isdir(path):
                i=0
                for dirpath, dirs, files in os.walk(path):
                    dir_size = 0
                    for file in files:
                        file_path = os.path.join(dirpath,file)
                        size=os.path.getsize(file_path)
                        dir_size += size
                        total+=size
                        if i == 0:
                            size_str = self.size_format(size)
                            file_sizes[os.path.basename(file_path)] = size_str
                    i=1
                    # rel_path = os.path.relpath(dirpath,os.path.dirname(path))
                    size_str = self.size_format(dir_size)
                    file_sizes[os.path.basename(dirpath)] = size_str

            else:
                print(f"File: {path}")
                size= os.path.getsize(path)
                total += size
                file_sizes[os.path.basename(path)] = self.size_format(size)
        return (self.size_format(total),file_sizes,total)
            
    def size_format(self,size):
        if size >= 1000000000:
            return f"{size/ 1000000000:.2f}GB"
        elif size >= 1000000:
            return f"{size / 1000000:.2f} MB"
        elif size >= 1000:
            return f"{size/1000:.2f}KB"
        else:
            return f"{size}B"
    #so basically you get the paths n shit and then after that display a list of the file names and the sizes 
    def file_send_request(self,paths): #TODO Add the name for each file in the paths list
        size,files,byte_size = self.get_total_size(paths)
        print(f"Total size: {size}")
        print()
        print(*[f"{key} : {value}" for key,value in files.items()],sep="\n")
        self.send_queue.put([size,paths,byte_size])
        print(files)
        self.network.send_with_type(self.network.conn,{"TYPE":"file_send_request","DATA":{"size":size,'files':files,'byte_size':byte_size}})

        #add files to queue and process if accepted or destroy if not accepted i think
        
    def send_chosen(self,paths,byte_size):
        """
        Make every path inside (paths) get sent one by one to send_selected
        Args:
            paths (List<str>): list of strings that include full paths  
        """
        self.total_sent = 0
        self.send_size = byte_size
        try:
            for path in paths:
                # if os.path.isdir(path):
                print(f"path for send_chosen:{path}")
                self.send_selected(path,os.path.dirname(path)) # get dirname as root to perserve folder structure and not add absolute paths to receiver
        except PermissionError:
            print("Permission error; can't send this file.")
    def send_selected(self,path,root):
        """
        Send file if path is file else recursively go through every file, while keeping parent dir

        Args:
            path (str): path wanting to send/folder wanting to look through
            root (str): path of dirname of current path
        """
        # recursion
        if os.path.isdir(path):
            try:
                files = os.listdir(path)
            except PermissionError:
                return
            for file in files:  
                self.send_selected(os.path.join(path,file),root)
        elif os.path.isfile(path):
            relative_path = os.path.relpath(path,root)
            self.send_file(path,relative_path)
    def send_file(self,file_name,relative_path):
        """
        Sends a message that its sending a file before sending raw data to the receiver
        Args:
            file_name (str): absolute path of the file
            relative_path (str): the file name relative to the folders it was in when selecting it in the explorer
        """
        size = self.get_file_data(file_name)[1]
        metadata = {"file_name":relative_path,"size":size}
        self.network.send_with_type(self.network.conn,{"TYPE":"file_start","DATA":metadata})
        with open(file_name,"rb") as s:
            x = 0
            while x < size:
                chunk = s.read(min(1024*1024,size-x))
                if not chunk:
                    return
                self.network.send_raw_data(chunk)
                x += len(chunk)
                self.total_sent += len(chunk)
            
        print('Done sending file.')
    def get_file_data(self,file_name):
            """
            Get file data for the path. Right now it's pretty redundant but maybe to be improved later
            Args:
                file_name (str): absolute path of the file
            """
            size = os.path.getsize(file_name)
            return file_name,size
    def receive_data(self,file_name,size):
        """
        Receive data until the whole file is sent.
        Args:
            file_name (str): relative path for the file
            size (int): size of the file in bytes
        """
        received = 0
        file_path = os.path.join(self.save_folder,file_name) #figure out why it doesn't make a folder in MacOS
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        print("path:",file_path)
        try:
            with open(file_path,"wb") as f:
                while received < size:
                    chunk = self.network.recv_all(self.network.conn,min(1024*1024, size-received))
                    if not chunk:
                        break
                    f.write(chunk)
                    received += len(chunk)
                    self.total_received += len(chunk)
                
        except PermissionError:
            print("Permission error; can't open file. (????)")
            while received < size:
                chunk = self.network.recv_all(self.network.conn,min(1024*1024, size-received))
                if not chunk:
                    break
                received += len(chunk)
                
        self.network.listen_for_commands = True
