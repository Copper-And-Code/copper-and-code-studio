# FTP Server (1024×600)

The [FTP Server](../../480x480/ftp-server/README.md) on the 1024×600 screen of the STM32H7_CORE:
the same code. The address, the user, the password and the folder the clients see are on the
left, the client, the transfer and the storage on the right, and a longer log under them.

On the STM32H7_CORE V1.3 the network is a Copper and Code Link companion (V13LINK firmware), which
has four sockets: the server, the client's control connection, a passive listener and its data
connection. So one client at a time, and a client set to a single connection (in FileZilla: Site
Manager → Transfer Settings → Limit number of simultaneous connections, 1).

Checked in the simulator, not on a board.
