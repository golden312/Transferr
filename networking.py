import socket,threading,queue,time,json
class NetworkManager:
    def __init__(self):
        self.HEADER = 64
        self.ip = socket.gethostbyname(socket.gethostname())
        self.port = 5000
        self.find_port = 5001
        self.conn = socket.socket()
        self.is_host = False
        self.queue = queue.Queue()
        self.transfer_queue = queue.Queue()
        self.guess = False
        self.listen_for_commands = True
        
        
    # def set_dependencies(self,ui: "App",ft:"FileTransfer") -> None:
    #     self.ui = ui
    #     self.ft = ft
    def setup_connection(self):
        if self.find_host():
            self.connect()
            self.queue.put({{"command":"setup_connection_connected"}})
        else:# no host, hosting
            self.queue.put({"command":"hosting"})
            self.searching = True
            threading.Thread(target=self.host_udp,daemon=False).start()
            self.start()
            self.queue.put({"command":"setup_connection_host"})
        
    
    def find_host(self):    
        self.udp_sock = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        self.udp_sock.bind(("",5001))
        self.queue.put({"command":"destroy_connect_btn"})
        print("Looking for connection..")
        try:
            #if receive data and its join then connect to peer
            data, addr = self.udp_sock.recvfrom(1024)
            if data == b"Join":
                self.ip = addr[0]
                return True
            else:
                print("Someone is writing some bullshit:",data)
        except socket.timeout:
            return False
            
    def host_udp(self):
            #declare var and allow broadcasting
            self.is_host = True
            self.udp_sock.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_BROADCAST,
            1)
            self.queue.put({"command":"search_for_connection"})
            x=0
            #periodically send udp info to every device connected to the network listening on same port 
            while self.searching:
                x+=1
                time.sleep(0.1)
                self.udp_sock.sendto(b"Join",("255.255.255.255",self.find_port))
                if x%20 ==0:
                    print("sending udp info")
    def connect(self):
        #declare socket
        s = socket.socket()
        s.connect((self.ip,self.port))
        threading.Thread(target=self.listen,args=(s,),daemon=False).start()
        self.conn = s
    def connect_debug(self):
        s = socket.socket()
        try:
            s.connect((self.ip,self.port))
            threading.Thread(target=self.listen,args=(s,),daemon=False).start()
            self.conn = s
            self.queue.put({"command":"setup_connection_connected","info":f"{self.ip,self.port}"})
        except:
            self.start()
            self.queue.put({"command":"setup_connection_host"})
            self.queue.put({"command":"hosting"})
            
    #is host
    def start(self):
        self.searching = True
        self.is_host = True
        #set socket and make list of connections
        self.connections = []
        s = socket.socket()
        s.bind((self.ip,self.port))
        s.listen()
        print(f"Listenining on {self.ip}:{self.port}")
        #allow set password
        threading.Thread(target=self.search_for_connections,args=(s,),daemon=False).start()
    def send_pass(self,password):
        self.password = password
        if self.is_host:
            threading.Thread(target=self.send_ready,daemon=False).start()
                # send_str(conn,{"TYPE":"ready_to_guess"})
        else:
            self.guess = True
            self.send_with_type(self.conn,{"TYPE":"password_guess","DATA":password})
    def send_ready(self):
        while self.searching:
            for conn in self.connections:
                print(conn)
                self.send_with_type(conn,{"TYPE":"ready_to_guess"})
            time.sleep(1)
    def search_for_connections(self,sock):
            while self.searching:
                conn,addr = sock.accept()
                self.queue.put({"command":"user_connected","info":f"{addr[0]},{addr[1]}"})
                print("SENT TO;",conn)
                self.connections.append(conn)
                threading.Thread(target=self.listen,args=(conn,),daemon=False).start()
    def listen(self,conn):
        if not self.is_host:
            self.connections = [conn]
        print(self.connections)
        while True:
            if self.listen_for_commands:
                raw_data = self.recv_data(conn)
                typ = raw_data["TYPE"]
                if typ == 'password_guess':
                    if self.is_host:
                        data = raw_data["DATA"]
                        self.queue.put({"command":"check_pass"})
                        if data == self.password:
                            self.password_handshake(conn)
                        else:
                            print("wrong password")
                            self.send_with_type(conn,{"TYPE":"wrong_password","DATA":""})
                            self.connections.remove(conn)
                            conn.close()
                            break
                elif typ == 'ready_to_guess':
                    if not self.guess:
                        self.queue.put({"command":"ready_to_guess"})
                elif typ == "wrong_password":
                    print("Wrong password.")
                    break
                elif typ == "right_password":
                    print("Right password")
                    self.queue.put({"command":"setup"})
                elif typ == "message":
                    data= raw_data["DATA"]
                    print("Peer:",data + "\n Prompt: ")
                elif typ == "FILE_START":
                    data= raw_data["DATA"]
                    self.transfer_queue.put({"command":"FILE_START","INFO":data})
                    self.listen_for_commands = False
    def password_handshake(self,conn):
        #password handshake for peers and let main loop know to start ui
        self.searching = False
        for con in self.connections:
            if con != conn:
                self.connections.remove(con)
        self.send_with_type(conn,{"TYPE":"right_password"})
        print("Connection successul")
        self.queue.put({"command":"password_handshake"})
        self.conn = conn
    def recv_all(self,conn,size):
        data = b''
        while len(data) < size:
            chunk = conn.recv(size - len(data))
            if not chunk:
                return None
            data += chunk
        return data

    def recv_data(self,conn):
        # print("Receiving data")
        header = self.recv_all(conn,self.HEADER)
        if header is None:
            return None
        data_len = int(header.decode().strip())
        data = self.recv_all(conn,data_len)
        return json.loads(data.decode())

    def send_with_type(self,conn,msg):
        data = json.dumps(msg).encode() 
        header = str(len(data)).ljust(self.HEADER).encode()
        conn.sendall(header)
        conn.sendall(data)
    def send_raw_data(self,data):
        self.conn.sendall(data)