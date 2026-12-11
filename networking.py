import socket,threading,queue,time,json,random,encryption,struct
KIND_JSON, KIND_CHUNK = 0,1
HEADER_FMT = "!BI"
HEADER_SIZE = struct.calcsize(HEADER_FMT)
MAX_FRAME = 1024 * 1024 * 16 
class ProtocolError(Exception):
    '''
    placeholder class just to add an exception for if length of chunk > max receivable length 
    '''
    pass
class NetworkManager:
    def __init__(self,transfer_port=5000,find_port=5001):
        self.own_ip = socket.gethostbyname(socket.gethostname())
        self.ip = socket.gethostbyname(socket.gethostname())
        self.port = transfer_port
        self.find_port = find_port
        self.conn = socket.socket()
        self.is_host = False
        self.queue = queue.Queue()
        self.transfer_queue = queue.Queue()
        self.guess = False
        self.searching = True
        self.private_key,self.public_key = encryption.generate_keys()
        self.conn_public_key = None
        self.send_lock = threading.Lock()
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
                    self.queue.put({"command":"discovered_ip","ip":addr[0],"port":addr[1],"name":data[3:].decode()})
                self.discovered.add(addr)  # if after a couple seconds if not receive another one then remove
            elif data[0:3] == b"ccc" and addr not in self.requested:
                self.requested.add(addr)
                self.queue.put({"command":"connection_request_received","addr":addr,"name":data[3:].decode()})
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
        reason = None
        while True:
            try:
                kind,payload = self.recv_frame(conn)
            except ConnectionError:
                reason = "Peer disconnected"
                break
            except ProtocolError as e:
                reason = f"Protocol error: {e}"
                break
            except OSError as e:
                reason = f"Connection lost: {e}"
                break
            except Exception as e:
                print(f"Listen error: {e}")
            try:
                if kind == KIND_CHUNK:
                    self.ft.on_file_chunk(payload)
                else:
                    self.handle_command(json.loads(payload))
            except ProtocolError as e:
                print(f"Protocol error: {e}")
                break
            except Exception as e:
                print(f"Listen error: {e}")
        self.queue.put({"command":"disconnected","reason":reason})
    def handle_command(self,msg):
        typ = msg["TYPE"]
        data = msg.get("DATA")
        if typ == "public_key":
            public_key_bytes = data
            self.conn_public_key = encryption.get_pub_key_from_bytes(public_key_bytes)
        elif typ == "file_start":
            
            self.ft.on_file_start(data)
        elif typ == "file_send_request":
            self.app.request_queue.put(data)
            # self.queue.put({'command':'received_file_send_request','data':data})
        elif typ == "send_request_decision":
            if data:
                self.ft.size,paths,byte_size,name = self.ft.send_queue.get_nowait()
                self.ft.send_size = byte_size
                self.queue.put({"command":"sent_file_ui_sent","item":name})
                self.ft.transfer_queue.put([paths,byte_size])
                # threading.Thread(target=self.ft.send_chosen,args=(paths,byte_size),daemon=True).start()
            else:
                self.ft.send_queue.get_nowait()
            self.app.waiting = False #what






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
        buf = bytearray(size)
        view = memoryview(buf)
        got = 0
        while  got < size:
            n = conn.recv_into(view[got:],size-got)
            if n == 0:
                raise ConnectionError("peer closed the connection")
            got += n
        return buf
    
    def send_frame(self,conn,kind,payload):
        header = struct.pack(HEADER_FMT, kind, len(payload))
        with self.send_lock:
            conn.sendall(header) # make sure other side is receiving or other senders would have to wait
            conn.sendall(payload)
    def recv_frame(self,conn):
        header = self.recv_all(conn,HEADER_SIZE)
        kind, length = struct.unpack(HEADER_FMT,header)
        if length > MAX_FRAME:
            raise ProtocolError(f"frame too large: {length} bytes")
        payload = self.recv_all(conn,length)
        return kind, payload
    def send_with_type(self,conn,msg):
        payload = json.dumps(msg).encode()
        self.send_frame(conn,KIND_JSON,payload)
    def send_chunk(self,data):
        self.send_frame(self.conn,KIND_CHUNK,data)
