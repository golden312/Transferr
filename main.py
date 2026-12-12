from ui import App
from networking import NetworkManager
from file_transfer import FileTransfer

network = NetworkManager()
file_transfer = FileTransfer(network)
app = App(network,file_transfer)
network.setup_ft_app(file_transfer,app)
app.start(debug=1)

# TODO: DONE sending one by one in a queue
# TODO: Show pending sends (no progress bar window, rather add a percentage bar and put last 5 downloads in the bottom panel)
# TODO: Encryption
# TODO: DONE. CHECK IF IT WORKS. Make it so that if someone connects they send a "cancel discovery" so that it doesnt show that they can still be discovered
# TODO: add hashing to make sure no corruption for files
# TODO: REFACTOR FRAMING