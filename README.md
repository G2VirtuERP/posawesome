<div align="center">
    <img src="https://frappecloud.com/files/pos.png" height="128">
    <h2>POS G2Virtu</h2>
    <p><b>Point of sale for G2ERP: retail, supermarket and restaurant, online or offline.</b></p>
</div>

POS G2Virtu is a point of sale for **G2ERP**, built on Frappe v16 with Vue 3 and Vuetify 3.
It started as a fork of [POS Awesome](https://github.com/ucraft-com/POS-Awesome) and adds offline selling for
large catalogues, supermarket and fine-dining features, FBR invoicing, themes and 17 languages.

Full guide: the **User Guide** inside the app (desk > POS G2Virtu > User Guide), the Help tab of every
setup form, and the [wiki](https://github.com/ggraza/posawesome/wiki).

---

### Highlights

**Selling**
- Fast till for barcodes, weighing-scale labels, GS1 barcodes and search, with list or card view
- Batches, serial numbers, UOM barcodes and prices, template items with variants
- Returns, item exchange and replacement, credit sales with due date, customer credit and loyalty points
- Split payments, gift cards and store credit, wallet / bank QR, Mpesa, card approval codes, e-receipts
- POS Offers, coupons, referral codes, mix-and-match deals, time and day offers, reduced-price labels

**Works offline**
- The catalogue (30,000+ items, barcodes, prices, stock, customers and offers) is kept on the till
- Keeps selling when the server or internet is down; 1,500+ sales wait on the till and upload by themselves
- Each sale has its own id, so a retried upload never makes two invoices
- Install as an app (PWA) on a PC, Android tablet or iPad; it opens even when the server cannot be reached

**Supermarket**
- Manager approval by PIN or card, voids with reasons, cash drawer, cash pickups, X / Z reports, training mode
- Quick keys, weight from a USB / serial scale, qty × scan, hotkeys
- Shelf-edge labels, stock count, goods receiving, stock requests, low stock, till monitor and manager dashboard

**Restaurant and fine dining**
- Order types, zones, floor plan, waiter app, kitchen tickets (KOT) and kitchen display
- Seats, courses, modifiers, allergens, split bills, service charge, tips, reservations and guest feedback

**Tax**
- FBR invoices: sent when printed, with the FBR number on the receipt

**Your POS, your way** (each user chooses; nothing changes until they do)
- **My Settings**: profile, password, language, theme, top bar and buttons, own keyboard shortcuts
- **17 languages** besides English, right to left for Urdu, Arabic and Farsi, with your own translations
- **23 themes**, light and dark, and an adjustable items / cart width
- **Your brand**: your own name and logo on the top bar
- Confirm Payment: choose the first button; optional Submit & Print without FBR

---

### Requirements

- Frappe v16 and the G2ERP (ERPNext) app v16
- Python 3.14 and the Node version Frappe v16 asks for
- For offline mode and scales: Chrome or Edge on the till

### Install

```bash
cd ~/frappe-bench
bench get-app https://github.com/ggraza/posawesome --branch master
bench setup requirements
bench build --app posawesome
bench --site <your-site> install-app posawesome
bench --site <your-site> migrate
bench restart
```

### Update

```bash
cd ~/frappe-bench
bench --site <your-site> backup --with-files
cd apps/posawesome && git pull && cd ../..
bench --site <your-site> migrate
bench build --app posawesome
bench restart
```

Then reload the POS on every till (Ctrl+Shift+R). Try every update on a copy of the site first.

During migrate the app prints `POS G2Virtu custom fields: X added, Y updated, Z unchanged`. Its custom fields are
not fixtures: only new or changed fields are written, which keeps migrate fast.

Coming from the v14 version? See [MIGRATION_v16.md](MIGRATION_v16.md).

---

### First setup

1. **POS Profile**: company, warehouse, price list, payment methods and users. The tabs follow the order you set a till up.
2. Turn on what you need, each with its own checkbox: offline mode (Offline and Devices), supermarket features
   (Supermarket), restaurant (Restaurant and KDS), FBR (Printing and FBR), themes and default language (Screen and Search).
3. Open a shift on the till: **POS G2Virtu > RMS Terminal** (retail and supermarket) or **Captain** (waiter app).

---

### Support

- Email: [info@g2virtu.com](mailto:info@g2virtu.com)
- Issues: [GitHub issues](https://github.com/ggraza/posawesome/issues)

### Credits and license

Based on POS Awesome by Youssef Restom and contributors. Licensed under the GNU General Public License v3
(see [license.txt](license.txt)).
