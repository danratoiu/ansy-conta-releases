# Publicare sigură Ansy Conta

Nu înlocui `latest.json` în același commit cu un instalator nou care încă nu
există public. Păstrează numele exact indicat în catalog:
`ansy-conta-setup-VERSIUNE.exe`.

1. În GitHub Desktop, creează o ramură de staging din `main`, copiază
   instalatorul cu numele exact, păstrează `latest.json` și instalatorul actual
   neschimbate, apoi publică ramura și deschide un pull request către `main`.
   Așteaptă verificarea `verify-updater`, apoi fă merge.
2. Pe o ramură nouă pornită din `main`, înlocuiește doar catalogul
   cu cel produs de build. Păstrează instalatorul anterior la promovare
   (clienții pot avea catalogul vechi în cache).
3. Creează pull request. Verificarea `verify-updater` descarcă anonim URL-ul
   exact din catalog (HTTP 200), verifică numărul de octeți și SHA-256, verifică
   fișierele propuse și păstrează instalatorul anterior. Merge numai după
   PASS și după actualizarea ramurii la ultima versiune a lui `main`.
4. Verifică rezultatul pe `main` în Actions; poți rula și
   `Verifica-Publicarea.ps1 -VerificaCatalog` pentru confirmare independentă.
   Nu executa instalatorul pentru verificarea catalogului.

Pentru a face gate-ul obligatoriu, configurează protecția pentru `main`:
pull request obligatoriu (0 aprobări dacă lucrezi singur), status check
`verify-updater` obligatoriu și ramura la zi înainte de merge; fără bypass
pentru administratori. Doar existența workflow-ului nu blochează push-urile.
Nu șterge instalatorul încă referit de catalog. Păstrează cel precedent
până după perioada în care clienții pot utiliza catalogul vechi.
