import os,threading

class FileTransfer:
    def __init__(self,network):
        self.network = network
        self.queue = network.transfer_queue
        self.save_folder = "C:\Saved" #change with ui
        threading.Thread(target=self.process_queue,daemon=False).start()
        
    def process_queue(self):
        """
        Processes queues put in from the App class. What gets put in a queue is:
        {"command":x (capital), "info":y} where "info" isn't always needed
        """
        while True:
            event = self.queue.get()
            command = event["command"]
            if command == "FILE_START": 
                info = event["info"]
                size = info["size"]
                file_name = info["file_name"]
                self.receive_data(file_name,size)

    def send_chosen(self,paths):
        try:
            for path in paths:
                os.startfile(path)
                # if os.path.isdir(path):
                #     self.send_selected(path,os.path.dirname(path))
                # else:
                #     self.send_selected(path,os.path.basename(path))
        except PermissionError:
            print("ok")
    def send_selected(self,path,root):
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
        size = self.get_file_data(file_name)[1]
        metadata = {"file_name":relative_path,"size":size}
        print("info:",metadata)
        self.network.send_with_type(self.network.conn,{"TYPE":"FILE_START","DATA":metadata})
        with open(file_name,"rb") as s:
            x = 0
            while x < size:
                chunk = s.read(min(1024*1024,size-x))
                if not chunk:
                    return
                self.network.send_raw_data(chunk)
                # print("Chunk sent:",chunk)
                x += len(chunk)
        print('done')
    def get_file_data(self,file_name):
            size = os.path.getsize(file_name)
            return file_name,size
    def receive_data(self,file_name,size):
        received = 0
        file_path = os.path.join(self.save_folder,file_name)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        print("path:",file_path)
        try:
            with open(file_path,"wb") as f:
                while received < size:
                    chunk = self.network.recv_all(self.network.conn,min(1024*1024, size-received))
                    if not chunk:
                        break
                    # print("Chunk received:",chunk)
                    f.write(chunk)
                    received += len(chunk)
        except PermissionError:
            print("can't open")
            while received < size:
                chunk = self.network.recv_all(self.network.conn,min(1024*1024, size-received))
                if not chunk:
                    break
                received += len(chunk)
        self.network.listen_for_commands = True
