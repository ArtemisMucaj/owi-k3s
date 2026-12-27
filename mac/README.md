# A Mac for Hermes

macOS virtual machines, which Hermes uses next to its own Linux desktop: for Reminders, Notes, Calendar and other Apple apps, and for websites where you are signed in.

Apple's license only allows macOS on computers of Apple. `owi mac build` accepts it for you.

## Build one

```sh
sudo apt install --no-install-recommends qemu-system-x86 qemu-utils mtools git curl
echo 'options kvm ignore_msrs=Y' | sudo tee /etc/modprobe.d/owi-mac.conf
echo Y | sudo tee /sys/module/kvm/parameters/ignore_msrs

./owi mac build            # once: downloads and installs macOS. About 1 hour, without a question
./owi mac create anna      # a new Mac, in about 5 minutes
./owi mac connect anna     # Hermes will use it
./owi up
```

It needs an Intel processor with AVX2, 5 GB of free memory and 60 GB of free disk. Later, the base takes 16 GB and each Mac a few more. A Mac that runs uses 4.2 GB of memory and half a processor core. For its first 10 minutes it is busier.

## Use it

- **Ask Hermes**: "Add a reminder on the Mac: buy milk." The Mac is the desktop of all bots, for their usual tool `computer_use`. If it is off, they use their Linux desktop, and say so.
- **Websites**: Chrome on the Mac is the browser of Hermes, with its vault for the passwords. If the Mac is off, Hermes uses its Linux browser, which has other sign-ins. To choose that one, say "in your Linux browser". Chrome closes after 30 minutes without use. Each bot has its own vault, but they share the sign-ins of Chrome.
- **Approvals**: the bots click and type without asking, on the Mac and on Linux. Hermes adds this to the settings of each bot when it starts (`cua:` in `command_allowlist`). To be asked again, keep only the actions there that you want to allow.
- **Apps close by themselves** once nobody used them for 5 minutes, neither a bot nor you. An app with unsaved work stays open.
- **Watch it**: the screen view of the bot shows the Mac. You can take control there, and Hermes waits. To see its Linux desktop instead, ask Hermes, or run `/mac/screen linux` in its terminal.
- **From your phone**: `./owi mac screen anna` prints the address and the password.
- **Apple Account**: take control, and sign in in System Settings. Use a second account and share your lists with it: Apple could lock an account that it finds in a virtual machine, and Hermes can use all that the account can see.
- **Passwords**: in `k8s/desktop.env`. `create` generates them. To choose them, set them there before: see `k8s/desktop.env.example`.
- **On and off**: `./owi mac start anna` and `./owi mac stop anna`. A Mac that is on starts again with this machine.
- **Updates**: macOS does not update by itself. Once a month, take control and open Software Update.

## Several people, several bots

- **One Mac for each person**, because a Mac has one Apple Account: `./owi mac create ben`. It gets its own passwords, keys and serial number. This repository runs one Hermes, and `connect` chooses its Mac. For a second Hermes, in another namespace, `mac/k8s` is what to copy.
- **All bots of a Hermes share its Mac.** It has one screen, so they take turns for apps. Chrome does not need the screen: they can browse at the same time.

## How it works

| File | What it does |
|---|---|
| `owi-mac` | Builds, creates and runs the Macs, with QEMU |
| `provision/install.sh` | Installs macOS, from Apple's own installer |
| `provision/base.sh` | What every Mac shares: cua-driver, Chrome, and less in the background |
| `provision/user.sh` | What is different in each: the user, the passwords and the keys |
| `provision/session.sh` | Checks that Hermes can use it |
| `k8s/commands/` | What Hermes runs, in `/mac`, and a skill with tips for the apps |
| `k8s/plugin/` | Makes the Mac the browser and the desktop of Hermes, and falls back to Linux |

- **No clicks**: Apple's guest agent runs the scripts as root, also in the installer. macOS only starts it in a virtual machine, and Apple refuses accounts there. So a finished Mac no longer sees that it is one.
- **Protections**: System Integrity Protection is off while the base is built, because only then can a script allow cua-driver to use the screen. It is on in every Mac.
- **Network**: Hermes reaches its Mac with SSH, and nothing else on this machine. The Mac reaches the internet, but not your network or this machine: it has a firewall, which only its administrator can change. Hermes does not have that password.
- **Files**: `~/.local/share/owi-macs`, and the passwords in `k8s/desktop.env`. The disks of the Macs need the one of `base`: do not change it.
- **No graphics card**: the driver of NVIDIA crashes with the one that Quickemu has for macOS. The processor draws the screen.
- **Hermes updates**: `k8s/commands/launcher.sh`, `k8s/plugin/` and `k8s/hermes.yaml` are written for Hermes 1.1.1. Check them when you update it, and `DRIVER_VERSION` in `owi-mac`.
