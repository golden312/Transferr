from ui import App
from networking import NetworkManager
from file_transfer import FileTransfer

network = NetworkManager()
file_transfer = FileTransfer(network)
app = App(network,file_transfer)
network.setup_ft_app(file_transfer,app)
app.start(debug=True)

# TODO: Make it so that u can send and receive at once
# TODO: Encryption
# TODO: DONE. CHECK IF IT WORKS. Make it so that if someone connects they send a "cancel discovery" so that it doesnt show that they can still be discovered
# TODO: add hashing to make sure no corruption for files
# TODO: REFACTOR FRAMING