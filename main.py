from ui import App
from networking import NetworkManager
from file_transfer import FileTransfer

network = NetworkManager()
file_transfer = FileTransfer(network)
app = App(network,file_transfer)
network.setup_ft_app(file_transfer,app)
app.start(debug=0)

# TODO: DONE sending one by one in a queue
# TODO: ur done sending requests one by one but make sure that you show which ones are pending and DONT download two packages at once.
# TODO: Encryption
# TODO: DONE. CHECK IF IT WORKS. Make it so that if someone connects they send a "cancel discovery" so that it doesnt show that they can still be discovered
# TODO: add hashing to make sure no corruption for files
# TODO: REFACTOR FRAMING