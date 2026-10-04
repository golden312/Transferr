from ui import App
from networking import NetworkManager
from file_transfer import FileTransfer

network = NetworkManager()
file_transfer = FileTransfer(network)
app = App(network,file_transfer)
app.start()