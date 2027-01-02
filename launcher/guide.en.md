# Guide: the Warband co-op campaign, for two

You both play the same Mount & Blade: Warband campaign, each with their own character and party, on the same map. You fight together, and the world is saved.

One of you is the **host**: the world lives and runs on their computer. The other one is the **friend**, who joins the host's world. The friend can only play
while the host keeps the game running.

| Step | Host | Friend |
|---|---|---|
| 1. Preparing the computer | yes | yes |
| 2. Installing | yes | yes |
| 3. ZeroTier | creates the network | joins it |
| 4. Firewall | yes | no |
| 5. First start: the key and the name | yes | yes |
| 6. The game | `coop host` | `coop join <address>` |

Commands are typed in the app called Terminal (or Konsole). Copy them one at a time and press Enter.

## 1. Preparing the computer (both of you)

You need:

- **Linux** and **Steam** installed the normal way, from your system. The Flatpak version of Steam has not been tried.
- **Mount & Blade: Warband** bought and installed on **your own** Steam account; each of you plays with their own account.
- **Proton Experimental**: in Steam, go to your Library, search for `Proton Experimental` and press Install.
- The programs `python3` (3.11 or newer) and `cabextract`. The host also needs `gamescope`.
- About **5 GB** of free space: a separate copy of the game is made. Your Steam game and its saves are not touched.

On Arch, CachyOS or Manjaro, install the programs like this (the friend can leave `gamescope` out of the list):

```bash
sudo pacman -S --needed python cabextract gamescope
```

On Ubuntu or Debian:

```bash
sudo apt install python3 cabextract gamescope
```

## 2. Installing (both of you, from the same package)

The host gives the friend the file `warband-coop-<versiune>.tar.gz`. You must both have **exactly the same version**.

1. Extract the file in Downloads (right click, Extract here). A folder called `warband-coop` appears.
2. Open the Terminal in that folder and type:

   ```bash
   ./instaleaza
   ```

The script downloads about 175 MB from the official sources: WSE2 (the modified game engine) from GitHub and the DirectX libraries from Microsoft.
At the end it says what is still missing, if anything is. Everything goes into the `Games/warband-coop` folder in your home folder.

For another place, give it an empty folder: `./instaleaza /cale/folder`. Then use it instead of `~/Games/warband-coop` in the commands below.
When you get a new version of the package, first stop the game (`coop stop`) and do the same steps: the program changes, but the world, the character and the key stay.

## 3. ZeroTier: a network just for the two of you

ZeroTier connects your computers as if they were in the same house, with no router settings.

**Host, only once:**

1. Install ZeroTier (`zerotier-one`, see https://www.zerotier.com/download/) and start it:

   ```bash
   sudo systemctl enable --now zerotier-one
   ```

2. Make an account at https://my.zerotier.com and create a network. Leave it **private** (Private). It has a 16-character code, the Network ID.
3. Send the network code to your friend.

**Both of you**, with the network code in place of `NETWORK_CODE`:

```bash
sudo zerotier-cli join NETWORK_CODE
```

The **host** then approves both computers on the network's page (the Auth checkbox under Members). Check on each one:

```bash
sudo zerotier-cli listnetworks
```

It must say `OK`, and at the end of the line your address appears, for example `10.147.17.5/24`. The friend needs the **host's address** (without `/24`).
On the same line, the name starting with `zt` is the ZeroTier interface; the host needs it for the next step.

## 4. Firewall (host only)

If you have the `ufw` firewall turned on, it stops your friend at the door. Open only the game's ports, and only for the ZeroTier network. Run the command yourself, with
your interface name in place of `ztXXXXXXXX`:

```bash
sudo ufw allow in on ztXXXXXXXX to any port 7240:7263 proto udp comment 'warband coop'
```

The rest of the internet stays blocked. When you no longer play, remove the rule with:

```bash
sudo ufw delete allow in on ztXXXXXXXX to any port 7240:7263 proto udp
```

If `sudo ufw status` says `inactive`, you have nothing to do. With another firewall, open UDP 7240–7263 only on the ZeroTier interface.
Do not open ports on your router: there is no need.

## 5. First start: the key and the name (each on their own computer)

**The serial key.** The game copy is new, so it may ask you once for the serial key. Use **your own key**: in Steam, go to your Library, right click on
Warband, Manage, CD Keys. Type it into the game window. It stays only on your computer.

- The key is personal: do not send your friend your key and do not ask for theirs.
- Do not send anyone the `~/Games/warband-coop/pfx-client` folder: the key is stored there.

**The profile name.** The game keeps a player profile, with a name. **Your names must be different.** If they are the same, the second player gets the message
`Your profile name is used by another player.` and cannot join. Decide in advance who uses which name. If you got this message, one of you
goes to the main menu, makes a profile with another name and joins again.

**If after creating the profile you stay in the menu with Host Game and Join Game**, do not pick anything: exit the game, type `~/Games/warband-coop/coop stop`, then start
again with the same command. The second time it goes into the world by itself.

The profile name is not the character name: you choose that one when you create your character.

## 6. The game

**The easiest way, for both of you:** the menu.

```bash
warband-coop
```

If the terminal cannot find the command, type `~/.local/bin/warband-coop`.

Choose with the arrows and Enter or with the number; `q` or Esc takes you back. On the right you see the world, who is in the game and what the selected line does.
Everything that happens shows up in the menu: progress, questions, errors, logs. The menu also starts Steam, if needed.

On the first start the menu takes the system language: Romanian or English. You can change it anytime from the first screen, at **Limba / Language**; it is remembered.

- **Play** starts the world and your game (host). **Join a friend** remembers addresses. The address you give your friend is shown on the right.
- Starting takes a while; with Esc you let it continue in the background. You can close the menu: the world keeps running in the background. Stop it from the menu, with **Save and stop**, or with `coop stop`.
- **New game:** a campaign from scratch, with its own name. The current one stays. You make your character in the game, the first time you join.
- **Worlds and saves:** all the campaigns, with the in-game day and the characters of each. You can rename, copy or delete them. A deleted world goes to
  **Deleted worlds**, where you can bring it back or delete it for good. You cannot delete your only world.
  This is also where you bring in a .sav file from your friend.
- **Older saves:** the automatic copies of the selected world (the last 5 and the last one from each day played, 7 days) and named restore points, which stay until you delete them.
  Points can be renamed and deleted; automatic copies and set-aside saves can be deleted, except the copy of the current save. Only with the world stopped.
  Before loading you see the day, the characters (level, renown, money, men, fiefs, kingdom, location) and how many in-game days you go back.
  Saves made before the version with details show only the day.
- **New character** (host only, with their game closed): in the same world; the current one is set aside, with everything they have. **Change character** takes you back to an old one.
  The friend's characters are changed from there too, while they are not in the game. A world holds 16 characters.
  **Rename** takes letters without diacritics, digits and spaces, at most 28; a connected friend sees the new name right away.
  **Delete character** is permanent: it first makes a restore point (“before deleting ...”), then the level, money, items, men,
  companions (they return to the taverns), quests and relations are gone, and the fiefs go back to the kingdom. It does not work while the character is in the game, in a battle, in a siege or is king.
- **Who is in the game** (host, under tools): the players on the map and their lag. A notification appears when your friend joins or when the server crashes.
- **World rules:** damage, battle size, what happens when you fall.
- **Settings:** game language, window, frame limit, vsync, MangoHud, world rules, how often it saves, notifications, and stopping the world when nobody is in the game anymore.
- **Tools and checks:** check everything, test the connection with your friend, make the package for them, update from a package, put the menu in the app list, logs, the guide.
  A long text scrolls with the arrows, PgUp and PgDn; `/` searches in it, `n` jumps to the next match.

When a new version comes out: one of you chooses **Make the package for your friend**, the other puts the file in Downloads and chooses **Update from a package**. Both are under **Tools and checks**.

Below are the same things, done with commands. Both of you start Steam and leave it open.

**Host:**

```bash
~/Games/warband-coop/coop host
```

The first time takes a few minutes: the game is copied and the module is prepared. When it says “Everything is running”, your friend can join. Leave the Terminal window open.

**Friend**, with the host's ZeroTier address in place of the one in the example:

```bash
~/Games/warband-coop/coop join 10.147.17.5
```

The friend's first start also takes a few minutes, with the same preparations. Their Terminal is free again after “The client has started”.

The first time you join, each of you creates a character. Next time you find it where you left it.

- **Time on the map:** the world moves while you ride and stands still while you stay put or are in a menu. With two players, it moves if either of you is riding or waiting.
  - **Space** stops the world for everyone, and another Space or a move click starts it again; anyone on the map can press it. While standing still, Space lets time pass.
  - **The button above the date** shows `Paused`, `1x` or `3x`, and above it it says why. Clicking it does what Space does; hover over it to see what each player is doing.
  - **Ctrl, a short press:** you ask for or approve 3x; another one withdraws it. The world moves three times faster when everyone who is riding or waiting has approved; someone just standing does not count. While anyone is in a battle, in a scene or in a menu, the world moves normally. If you are all resting (“Wait here”), time passes three times faster on its own.
- **World rules** are chosen by the host at start and are kept for next time: `coop host --damage 50` (25, 50 or 100), `--battle-size 300` (40–500), `--fallen privesc` (when you fall, you watch the battle) or `--fallen soldat` (you continue as one of your men, the default).
  While the world is stopped you can click where you want to go; you set off toward the last place chosen.
- **The map conversations** appear in the original window. If something does not look right, Ctrl+D on the map brings back the old one.
- **Quests and politics** belong to each player: you can both take the same quest, serve different kings or have your own kingdom. From your town or village you see reports and prices (“Show reports.”).
- **Arena:** the arena master also lets you into the free-for-all fight. If you both ask him in the same town, you enter the same fight, each for themselves.
- **Battle** opens in the same window, and at the end you go back to the map. Do not close the game in between.
- **Did your friend's game crash?** Close the leftover window, type `~/Games/warband-coop/coop stop`, then join again with `coop join`.
- **Did the host's game crash?** Again `coop stop`, then `coop host`. This saves and stops the world for both of you, so the friend also joins again after “Everything is running”.
- **Did the server crash?** The host's launcher restarts it by itself from the last save and opens the host's game again. When it says “The world is running again”,
  the friend runs `coop stop` and joins again.
- **The friend is done:** they exit from the game menu, then `~/Games/warband-coop/coop stop`. “Nothing is running” is a good answer: the game was already closed.
- **The host is done:** also `~/Games/warband-coop/coop stop`. It saves the world, then stops the servers. Do not turn off the computer before it says “Stopped.”

The world saves itself about once every 5 minutes, when no player is moving on the map: while moving, a save would look like a jump. After 10 minutes with no chance it saves anyway, and `coop stop` always saves right away. The last 5 good copies are in `~/Games/warband-coop/backups`; they may cover only
the last few minutes.

## If something does not work

| What you see | What you do |
|---|---|
| `Permission denied` at `./instaleaza` | type `python3 instaleaza` |
| `cabextract is missing` | install it (step 1) and run the script again |
| `the SHA-256 sum differs` | the downloaded file is not the expected one; run it again, and if it keeps happening, tell the host. Do not skip the check |
| `Cannot find the Warband game` or `Proton Experimental` | install them from Steam. If they are on another disk, write the path in `~/.config/warband-coop.ini`, as the message shows |
| `Steam is not running` | start Steam and wait for it to load |
| `A session started by the launcher is already running` | `~/Games/warband-coop/coop stop`, then the command again |
| `UDP ports already used` (host) | another program is holding the ports, usually another copy of the campaign: stop that one |
| `The save was not confirmed` at `coop stop` | nothing was stopped; type `coop stop` once more. If it keeps happening: `coop stop --force`, which loses what was played after the last save |
| The friend cannot connect | 1. did the host see “Everything is running”? 2. does `ping` to the host's address work? 3. does `listnetworks` say `OK` for both? 4. did the host do step 4? |
| They get onto the map, but not into battle | only 7240 is open in the firewall; the whole 7240–7263 range is needed |
| The game draws only 60 frames per second and you want more | it waits for the screen so that motion is smooth; in `~/.config/warband-coop.ini` write `vsync = nu` under a `[client]` line |
| `Your profile name is used by another player.` | you have the same profile name: step 5 |
| `Incorrect authorization key.` | the server did not accept your identity. Check the host's ZeroTier address and that each of you uses their own account and key |
| The game window closes right away | run `./instaleaza` from the package again, then look in `~/Games/warband-coop/logs/client.log` |

**Uninstalling:** stop the game with `coop stop`, then delete the `~/Games/warband-coop` folder and the `~/.config/warband-coop.ini` file. The world and
the characters are lost, so copy the `backups` folder first if you want to keep them. The Steam game stays as it was.

## What is in the package

The module is a modified version of **Warband Together**, by **OmerF-CS** (https://github.com/OmerF-CS/Warband-Together), under the CC BY-NC-SA 4.0 license:
you can pass it on for free, with the author's name and under the same license. The details are in `CITESTE.md` and `LICENTA`.
The game, WSE2 and the DirectX libraries are not in the package; each of you gets them from their source.
