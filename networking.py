import socket,threading,queue,time,json,random,encryption
class NetworkManager:
    def __init__(self,transfer_port=5000,find_port=5001):
        self.HEADER = 64
        self.own_ip = socket.gethostbyname(socket.gethostname())
        self.ip = socket.gethostbyname(socket.gethostname())
        self.port = transfer_port
        self.find_port = find_port
        self.conn = socket.socket()
        self.is_host = False
        self.queue = queue.Queue()
        self.transfer_queue = queue.Queue()
        self.guess = False
        self.listen_for_commands = True
        self.searching = True
        self.private_key,self.public_key = encryption.generate_keys()
        self.conn_public_key = None
    def setup_ft_app(self,ft,app):
        self.ft = ft
        self.app = app
    #discovering connections
    def discover(self):
        '''
        Initiates a socket that sends and listens for udp requests. 
        '''
        #init socket
        self.udp_sock = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        self.udp_sock.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
        self.udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.own_ip = self.get_ip(socket.socket(socket.AF_INET,socket.SOCK_DGRAM))
        self.udp_sock.bind(("",self.find_port))
        #init vars
        self.discovered = set()
        self.requested = set()
        #threads
        threading.Thread(target=self.receive_discovery_info,daemon=True).start()
        threading.Thread(target=self.send_discovery_info,daemon=True).start()
    def get_ip(self,s):
        '''
        Returns local ip
        Args:
            s (socket): redundant udp socket 
        '''
        try:
            s.connect(("8.8.8.8",random.randint(100,10000)))    
            ip = s.getsockname()[0]
        except Exception:
            ip = socket.gethostbyname(socket.gethostname())
        finally:
            s.close()
        return ip

    def receive_discovery_info(self):
        """
        Handles the interaction between different ips sending discovery and connection requests
        """
        self.discovering = True
        while self.discovering:
            data, addr = self.udp_sock.recvfrom(1024)
            if addr[0] in (self.own_ip,'127.0.0.1'):
                continue
            if data[0:3] == b"ddd":
                print("passed1")
                if addr not in self.discovered:
                    print("passed2")
                    self.queue.put({"command":"discovered_ip","ip":addr[0],"port":addr[1],"name":data[1:].decode()})
                self.discovered.add(addr)  # if after a couple seconds if not receive another one then remove
            elif data[0:3] == b"ccc" and addr not in self.requested:
                self.requested.add(addr)
                self.queue.put({"command":"connection_request_received","addr":addr,"name":data[1:].decode()})
            elif data == b"stop_discovery":
                if addr in self.discovered:
                    self.queue.put({"command":"stop_discovery","addr":addr})
                    self.discovered.remove(addr)
            elif data == b"request_accepted":
                self.connected_ip,self.connected_port = addr
                self.connect()
                self.searching=False
                break
    def send_discovery_info(self):
            """Periodically send udp info to every device connected to the network listening on same port. """
            while self.searching:
                time.sleep(1)
                self.udp_sock.sendto(f"ddd{socket.gethostname()}".encode(),("255.255.255.255",self.find_port))
    def send_connection_request(self,addr):
        for _ in range(10):
            self.udp_sock.sendto(f"ccc{socket.gethostname()}".encode(),addr)
            #if still not accepted after 10 seconds add smth in queue to remove btn or wtv idfk
    def accept_connection(self,addr):
        """
        After confirming connection between the two devices, start this devices connection and then send request to other guy
        Args:
            addr (str): address of the device that sent the information
        """
        self.searching = self.discovering = False
        self.start_connection() #init connection before sending confirmation
        self.connected_ip = addr[0]
        for _ in range(100):
            self.udp_sock.sendto(b"request_accepted",addr) # send multiple times so basically impossible for there to be lost packets
            self.udp_sock.sendto(b"stop_discovery",("255.255.255.255",self.find_port))
    def start_connection(self):
        """
        This function is for the person who accepted the request. Initiate tcp socket and wait for connection.
        """
        self.tcp_sock = socket.socket()
        s = self.tcp_sock
        s.bind((self.own_ip,self.port))
        s.listen()
        threading.Thread(target=self.wait_for_connection,daemon=True).start()
    def wait_for_connection(self):
        """
        Wait for the other device to connect, rejecting other connections
        """
        while True:
            conn,addr = self.tcp_sock.accept()
            if addr[0] != self.connected_ip:   
                continue
            self.conn = conn
            threading.Thread(target=self.listen,args=(conn,),daemon=True).start()
            self.queue.put({"command":"start_file_selection"})
            break
    def connect(self):
        """
        This function is for the person who requested connection. Connect to the connection using tcp socket
        """
        #declare socket
        s = socket.socket()
        s.connect((self.connected_ip,self.port))
        threading.Thread(target=self.listen,args=(s,),daemon=True).start()
        self.conn = s
        self.queue.put({"command":"start_file_selection"})
    def listen(self,conn):
        """
        Listens for commands from the other device
        """
        while True:
            if self.listen_for_commands:
                raw_data = self.recv_data(conn)
                if raw_data is None:
                    self.queue.put({"command":"disconnected","info":conn})
                    break
                typ = raw_data["TYPE"]
                if typ == "public_key":
                    public_key_bytes = raw_data["DATA"]
                    self.conn_public_key = encryption.get_pub_key_from_bytes(public_key_bytes)
                elif typ == "file_start":
                    data= raw_data["DATA"]
                    print(data)
                    self.transfer_queue.put({"command":"file_start","info":data})
                    
                    self.listen_for_commands = False
                elif typ == "file_send_request":
                    data = raw_data["DATA"]
                    self.queue.put({'command':'received_file_send_request','data':data})
                elif typ == "send_request_decision":
                    decision = raw_data["DATA"]
                    if decision:
                        self.ft.size,paths,byte_size = self.ft.send_queue.get_nowait()
                        self.queue.put({"command":"sent_file_ui_sent"})
                        threading.Thread(target=self.ft.send_chosen,args=(paths,byte_size),daemon=True).start()
                    else:
                        self.ft.send_queue.get_nowait()
                    self.app.waiting = False
            else:
                time.sleep(0.1)


    #encryption
    def send_key(self):
        self.send_with_type(self.conn,{"TYPE":"public_key",'data':encryption.pub_raw(self.public_key)})
    
    #ui funcs:
    def send_request_decision(self,decision):
        '''
        Send request decision.
        '''
        if decision:
            self.queue.put({"command":"sent_file_ui"})
            self.send_with_type(self.conn,{"TYPE":"send_request_decision","DATA":True})
        else:
            self.send_with_type(self.conn,{"TYPE":"send_request_decision","DATA":False})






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