from networking import ProtocolError
import os,threading,queue,json,time

class FileTransfer:
    def __init__(self,network):
        self.network = network
        self.send_queue = queue.Queue()
        self.transfer_queue = queue.Queue()
        self.save_folder = os.path.join(os.path.expanduser("~"), "Downloads", "Transferr") #sync with UI
        self.current_receive_size = 0
        self.total_received = 0
        self.total_sent = 0
        self.current_file = None
        self.remaining = 0
        self.send_size = 0
        

    def safe_path(self,rel):
        root = os.path.realpath(self.save_folder)
        path = os.path.realpath(os.path.join(root,rel))
        try:
            common = os.path.commonpath([root,path])
        except ValueError:
            return None
        if os.path.normcase(common) != os.path.normcase(root) or path == root:
            return None
        return path
    def send_id(self,get=False,add=False):
        try:
            with open("id.json","r") as f:
                id = json.load(f)["id"]
            if add:
                with open("id.json","w") as f:
                    json.dumps({"id":id+1},f)
        except FileNotFoundError:
            data = {"id":1}
            id = 1
            with open("id.json","w") as f:
                json.dump(data,f)
        finally:
            if get:
                return id

    def on_file_start(self,info):
        if self.current_file is not None:
            self.current_file.close()
            self.current_file = None
        path = self.safe_path(info["file_name"])
        if path is None:
            raise ProtocolError(f"unsafe file path: {info['file_name']}")
        os.makedirs(os.path.dirname(path),exist_ok=True)
        self.current_file = open(path,"wb")
        self.remaining = info["size"]
        if self.remaining == 0:
            self.finish_file()

    def finish_file(self):
        if self.current_file is not None:
            self.current_file.close()
            self.current_file = None
    def on_file_chunk(self,data):
        if self.current_file is None:
            raise ProtocolError("File data received with no file open.")
        if len(data) > self.remaining:
            raise ProtocolError("Received more data than the file size.")
        self.current_file.write(data)
        self.remaining -= len(data)
        self.total_received += len(data)
        if self.remaining == 0:
            self.finish_file()

    def send_check(self):
        while True:           
            if self.current_file is None:
                print("waiting for item in queue..")
                paths,size = self.transfer_queue.get()
                print(paths)
                print("Received item in queue. sending.")
                threading.Thread(target=self.send_chosen,args=(paths,size),daemon=True).start()
            else:
                time.sleep(0.5)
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
    def file_send_request(self,paths,name): #TODO Add the name for each file in the paths list
        size,files,byte_size = self.get_total_size(paths)
        print(f"Total size: {size}")
        print()
        print(*[f"{key} : {value}" for key,value in files.items()],sep="\n")
        print(f"fsr: {paths}")
        self.send_queue.put([size,paths.copy(),byte_size,name])
        self.network.send_with_type(self.network.conn,{"TYPE":"file_send_request","DATA":{"size":size,'files':files,'byte_size':byte_size,"name":name}})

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
                self.network.send_chunk(chunk)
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
