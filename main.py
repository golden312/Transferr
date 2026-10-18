from ui import App
from networking import NetworkManager
from file_transfer import FileTransfer

network = NetworkManager()
file_transfer = FileTransfer(network)
app = App(network,file_transfer)
network.setup_ft_app(file_transfer,app)
app.start(debug=False)

# TODO: Change file transfer; add a template to each transfer (sender maybe chooses the name?) (receiver gets to see the size of the transfer as well as click folders to list all of them in a frame [hopefully it's not too laggy])
# TODO: Add progress bar for both sender and receiver (make it so that u can keep total size or sum shit maybe add it with the queue next to paths so u can know the total size and update progress with ui periodically)
# TODO: Make it so that if someone connects they send a "cancel discovery" so that it doesnt show that they can still be discovered
