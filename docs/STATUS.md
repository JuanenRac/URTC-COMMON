<!-- GENERATED from spec/status.json by tools/status_table.py - do not edit by hand. -->

## What has run and what is pending

| Project | Maturity | What has run | Still pending |
|---|---|---|---|
| Tool head firmware (`URTC`) | functional | Run on a real board on the bench | a populated board has been run on the bench; of the heads that can burn only the soldering iron was tried, and no record says which version ran; its receive path and the bootloader of the master run on a PC against virtual boards |
| Flasher (`URTC-FLASHER`) | functional | Run on a real board on the bench | tried on a bench with a real board over USB-CAN; what changed since then has not been run on a board and is exercised against a simulated bootloader |
| Gateway in front of the bus (`URTC-GATEWAY`) | scaffolding | Run on a real board on the bench | It has been tried on a bench with a real board over USB-CAN; what changed since then has not been run on a board |
| Tester (`URTC-TESTER`) | functional | Run on a real board on the bench | tried on a bench with a real board over USB-CAN; what changed since then has not been run on a board and is exercised against fake transports only |
| Web studio (`URTC-WEB-STUDIO`) | functional | Run on a real board on the bench | tool control and firmware update were tried with a real board; the changes made since that trial and the panels it did not cover have not been used on a board |
| Updater (`URTC-UPDATER`) | established | Run against a simulated or fake board | A run on a real board |
| Smart rack (`URTC-SMART-RACK`) | functional | Run against a simulated or fake board | A run on a real board<br>It has never been run on a board<br>Real CAN/F-RAM/GPIO I/O needs a real PCB, which does not exist yet |
| Vision tool (`URTC-VISION-TOOL`) | functional | Run against a simulated or fake board | A run on a real board<br>and has never been run on a board or with a real sensor<br>real dual-modal capture and per-pixel calibration still need a real PCB and real cameras |
| Documentation generator (`URTC-DOCS`) | functional | Run against a simulated or fake board | A run on a real board<br>runs simulated nights of the comparison with faults and repairs; the nightly comparison of all the repositories has not yet been observed over real days |
| Shared protocol and code (`URTC-COMMON`) | functional | Run against a simulated or fake board | A run on a real board |

"What has run" is the `evidence` level of the manifest of each repository and "Still pending" is what its own notes say has not been done; a level below bench means that nothing of that row has run on a board.
