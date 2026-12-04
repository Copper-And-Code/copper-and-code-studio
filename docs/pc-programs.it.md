# MicroPython sul PC: file, comandi e rete

MicroPython è nato per le board, ma sul PC Copper and Code Studio lo esegue come **port unix**, un
vero programma del sistema operativo. Un'applicazione, o un programma senza pagine, può quindi
fare sul PC ciò che su una board non può: eseguire comandi, leggere e scrivere qualsiasi file,
aprire connessioni di rete, avviare thread, chiamare le funzioni C di una libreria di sistema.

Così il simulatore e gli eseguibili sono più di un'anteprima: un chiosco su un PC Linux, un banco
di prova che pilota strumenti da un pannello LVGL, un cruscotto che legge un log, o la parte PC di
un progetto per board, scritti nello stesso MicroPython.

L'esempio [`examples/1024x600/sysmon`](https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/examples/1024x600/sysmon)
è un cruscotto di questo tipo: CPU, memoria e disco letti da `/proc`, un grafico, e i processi più
attivi presi da `ps` eseguito con `os.system`. Su una board lo stesso progetto mostra ciò che
MicroPython sa lì.

![System Monitor nel simulatore](images/sysmon.png)

## Dove funziona

| | Comandi (`os.system`) | File | `ffi` | `socket` | `ssl` | `_thread` | `termios` |
|---|---|---|---|---|---|---|---|
| Simulatore su Linux, ed eseguibile in cartella per Linux | sì | sì | sì | sì | sì | sì | sì |
| Eseguibile a file unico per Linux | sì | sì | no | sì | no | sì | sì |
| Windows: simulatore | sì | sì | no | no | no | no | no |
| Nel browser | no | nella memoria della pagina | no | no | no | no | no |
| Su una board | no | la flash e la SD | no | dipende dalla board | dipende dalla board | dipende dalla board | no |

In tutte le versioni per PC `os` ha anche `getenv`, `putenv`, `unsetenv`, `listdir`, `ilistdir`,
`mkdir`, `rmdir`, `remove`, `rename`, `stat`, `statvfs`, `chdir` e `getcwd`, e ci sono `json`,
`re`, `hashlib` e `machine`. Il modulo `subprocess` non c'è.

L'eseguibile a file unico per Linux è collegato staticamente e lascia fuori `ffi` e `ssl`.
L'eseguibile in cartella e quello a file unico per Windows sono costruiti dallo stesso port
Windows del simulatore, ma i loro moduli non sono stati elencati uno per uno.

## Esempi

Tutti questi sono stati eseguiti sul runtime Linux dell'IDE, MicroPython 1.29.0.

**Un comando e la sua uscita.** `os.system` restituisce il codice di uscita. Per leggere ciò che
il comando ha stampato, mandalo in un file:

```python
import os

def run(command):
    out = "/tmp/lms_cmd.txt"
    code = os.system(command + " > " + out + " 2>&1")
    with open(out) as f:
        text = f.read()
    os.remove(out)
    return code, text

code, text = run("uname -sr")
```

**L'uscita senza file temporaneo**, con `ffi` e la funzione C `popen` (Linux, non
nell'eseguibile a file unico):

```python
import ffi

libc = ffi.open("libc.so.6")
popen = libc.func("p", "popen", "ss")
pclose = libc.func("i", "pclose", "p")
fread = libc.func("i", "fread", "piip")

def capture(command):
    stream = popen(command, "r")
    buf = bytearray(4096)
    chunks = []
    while True:
        n = fread(buf, 1, len(buf), stream)
        if n <= 0:
            break
        chunks.append(bytes(buf[:n]))
    return pclose(stream), b"".join(chunks).decode()
```

Allo stesso modo `ffi` raggiunge qualsiasi funzione di qualsiasi libreria condivisa: `fork`,
`kill`, `ioctl`, o l'API di una tua libreria.

**File**, ovunque l'utente possa scrivere:

```python
import os

with open("/home/me/readings.csv", "a") as f:
    f.write("22.5\n")
print(os.listdir("/home/me"), os.stat("/home/me/readings.csv")[6])   # dimensione in byte
```

**Un thread e un socket**, come in CPython, con i nomi di MicroPython:

```python
import _thread, socket

def serve():
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(socket.getaddrinfo("0.0.0.0", 8080)[0][-1])
    server.listen(1)
    while True:
        client, _ = server.accept()
        client.send(b"HTTP/1.0 200 OK\r\n\r\nhello from Copper and Code Studio\r\n")
        client.close()

_thread.start_new_thread(serve, ())
```

I thread del port unix girano senza un lock globale (`sys.implementation._thread` vale
`"unsafe"`): tieni le chiamate a LVGL nel thread principale e passagli i dati, per esempio con una
lista letta da un `lv.timer`.

## Un solo programma per il PC e per la board

`sys.platform` dice dove gira il programma: `"linux"` o `"win32"` sul PC, `"esp32"`, `"rp2"` o
`"pyboard"` (il port STM32) su una board. Tieni dietro di lui le parti che hanno bisogno del
sistema operativo:

```python
import sys

ON_PC = sys.platform in ("linux", "win32")

def temperature():
    if ON_PC:
        return 22.5            # oppure leggi un file, un socket, un comando
    from machine import ADC
    return ADC(0).read_u16() * 0.01
```

## Programmi senza pagine

**Esegui → Esegui programma…** dà a un programma senza pagine la cartella della sua flash come
`/`, come fa una board: `open()`, `os.listdir()` e gli altri percorsi di `os` restano lì dentro,
quindi `/tmp` è una cartella della flash, non quella del sistema. Questo imita una board; non è una
barriera: `os.system` e `ffi` raggiungono comunque tutto il sistema. I programmi con pagine, e gli
eseguibili, vedono il vero filesystem.

## Sicurezza

Un'applicazione eseguita nel simulatore o come eseguibile ha i permessi dell'utente che la avvia,
come qualsiasi script Python: può cancellare file, leggere chiavi, aprire connessioni. **Esegui
solo progetti e programmi di cui ti fidi**, come per il codice scaricato da qualsiasi posto. L'IDE
non li limita.

## Cosa è stato verificato

Il 14 novembre 2026 gli esempi di questa pagina sono stati eseguiti sul runtime Linux dell'IDE, e
la tabella è stata letta dai runtime stessi: il runtime Linux e quello a file unico per Linux in
modo nativo, il runtime Windows sotto Wine, che elenca i suoi moduli come farebbe Windows.
`os.system` ha funzionato su tutti e tre. Nulla di questa pagina è stato provato su un vero
Windows.
