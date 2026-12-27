# A Mac for Hermes

A macOS virtual machine, as the desktop and the browser of the bots: for Reminders, Notes, Calendar, and websites where you are signed in.

Apple's license only allows macOS on computers of Apple. `owi mac build` accepts it for you.

## Build one

```sh
sudo apt install --no-install-recommends qemu-system-x86 qemu-utils libspice-server1 mtools git curl
# macOS does not start without this setting of KVM
echo 'options kvm ignore_msrs=Y' | sudo tee /etc/modprobe.d/owi-mac.conf
echo Y | sudo tee /sys/module/kvm/parameters/ignore_msrs

./owi mac build            # once: downloads and installs macOS. About 1 hour, without a question
./owi mac create anna      # a new Mac, in about 5 minutes
./owi mac connect anna     # Hermes will use it
./owi up
```

It needs an Intel processor with AVX2, 5 GB of free memory and 60 GB of free disk. Later, the base takes 16 GB and each Mac a few more. A Mac that runs uses 5 GB of memory, and 1 GB of the graphics card.

## Use it

- **Ask Hermes**: "Add a reminder: buy milk." If the Mac is off, the bots use their Linux desktop and browser, and say so.
- **Watch it**: the screen view of each bot shows the Mac. You can take control there, and all bots wait.
- **Apple Account**: take control, and sign in in System Settings. Use a second account and share your lists with it: Apple could lock an account that it finds in a virtual machine, and Hermes can use all that the account can see.
- **Passwords of websites**: the vault of Hermes fills them in. Each bot has its own vault, but they share the sign-ins of Chrome.
- **Approvals**: the bots click and type without asking, on the Mac and on Linux (`cua:` in the `command_allowlist` of each bot).
- **Closing**: apps close after 5 minutes without use, and Chrome after 30.
- **On and off**: `./owi mac start anna` and `./owi mac stop anna`. A Mac that is on starts again with this machine.
- **Updates**: macOS does not update by itself. Once a month, take control and open Software Update.
- **Several people**: one Mac for each, because a Mac has one Apple Account. This repository runs one Hermes: a second one needs its own namespace.

## The parts

`vm/` has the Macs, and `hermes/` is how Hermes uses one. They only share `vm/macs access NAME`, which says how to reach a Mac: its address, its key, its screen and its driver. The Kubernetes manifests of `hermes/` are in `k8s/hermes-macos-desktop/`.

| Folder | What it does | Could be replaced by |
|---|---|---|
| `vm/` | Builds, creates and runs the Macs, with QEMU. Knows nothing of Hermes | |
| `hermes/` | The connection to the Mac, which the three below share | |
| `hermes/desktop/` | `computer_use` drives the Mac | [hermes-agent#103653](https://github.com/NousResearch/hermes-agent/pull/103653), a desktop on another machine |
| `hermes/browser/` | `browser_exec` and the vault use Chrome on the Mac | |
| `hermes/screen/` | The Mac in the screen view of the bots | [hermes-agent#168134](https://github.com/NousResearch/hermes-agent/pull/168134), screens from a plugin |

**To replace one of the last three**, delete its folder here and in `k8s/hermes-macos-desktop/`, and its line in `k8s/hermes-macos-desktop/kustomization.yaml`, then `./owi up`. The others work without it, and Hermes forgets its plugin and its section of the skill. `hermes/install` says what a part can have.

They are written for Hermes 1.1.1: check them when you update it.

**cua-driver**, with which Hermes sees and clicks, must have the version that Hermes expects: not a newer one. When you update Hermes, take the version from its `pm/lock.json`, set `DRIVER_VERSION` and `DRIVER_SHA256` in `vm/macs`, and run `./owi mac update-driver anna`. It takes seconds, and the sign-ins stay.

**To remove it all from Hermes**, run `./owi mac disconnect` and `./owi up`. Only the approvals stay. `./owi mac delete anna` deletes the Mac itself. In the repository, it is this folder, `k8s/hermes-macos-desktop/`, the lines with `mac` in `owi`, and what the README says about it.

## Good to know

- **Password of a Mac**: `create` writes it to `vm/desktop.env`, unless you set `MAC_PASSWORD_ANNA=` there before.
- **Protections**: System Integrity Protection is off while the base is built, because only then can a script allow cua-driver to use the screen. It is on in every Mac.
- **Network**: Hermes reaches its Mac with SSH, and nothing else on this machine. The Mac reaches the internet, but not your network or this machine: it has a firewall, which only its administrator can change. Hermes does not have that password.
- **Files**: `~/.local/share/owi-macs`. The disks of the Macs need the one of `base`: do not change it.
- **No clicks**: Apple's guest agent runs the scripts as root, also in the installer. macOS only starts it in a virtual machine, and Apple refuses accounts there. So a finished Mac no longer sees that it is one.
- **Graphics card**: macOS draws with the one of this machine, through [Reims](https://github.com/steelbrain/reims-vgpu), a virtual graphics card. Linux and the AI models keep using it too. It needs Linux 7.2 or later. Without that, the processor draws the screen, and the Mac works the same. `journalctl --user -u owi-mac@anna | grep draws` says which one it is.
- **Update Reims**: change `REIMS` and `REIMS_SHA256` in `vm/macs`, then stop and start the Mac. They delete old versions after some days. A Mac that has one keeps it.
