# Broker Brain

AI barter broker for BartPay / TRUUEKE — match advice, trade drafts, sales coaching.

**Port:** 8788 (USA) · 8789 (Mexico second instance)  
**Training guide:** [../docs/BROKER-TRAINING-GUIDE.md](../docs/BROKER-TRAINING-GUIDE.md)  
**Upload barter books:** `knowledge/books/` (see README there)

## Source status

Restored **2026-08-17** from operator backup `barter-backup-8-04-26`.  
**GitHub USA:** https://github.com/bartervegas-del/broker-brain  
**GitHub México (mismo código):** https://github.com/bartervegas-del/cerebro-broker

Copy env template before run:

```powershell
copy .env.example .env
notepad .env
.\run.ps1
```

Expert training UI: http://127.0.0.1:8788/knowledge/login
