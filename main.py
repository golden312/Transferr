from ui import App
from networking import NetworkManager
from file_transfer import FileTransfer

network = NetworkManager()
file_transfer = FileTransfer(network)
app = App(network,file_transfer)
network.setup_ft_app(file_transfer,app)
app.start(debug=False)


# TODO: Add a progress bar for the sender that shows that their file is being downloaded by the other user
# TODO: Make it so that u can send and receive at once  
# TODO: Make it so that if someone connects they send a "cancel discovery" so that it doesnt show that they can still be discovered
