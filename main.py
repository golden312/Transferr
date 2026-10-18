from ui import App
from networking import NetworkManager
from file_transfer import FileTransfer

network = NetworkManager()
file_transfer = FileTransfer(network)
app = App(network,file_transfer)
network.setup_ft_app(file_transfer,app)
app.start(debug=False)

# TODO: Fix progress bar freezing (optimize network thread)
# TODO: Add progress bar for both sender and receiver (make it so that u can keep total size or sum shit maybe add it with the queue next to paths so u can know the total size and update progress with ui periodically)
# TODO: Make it so that if someone connects they send a "cancel discovery" so that it doesnt show that they can still be discovered
