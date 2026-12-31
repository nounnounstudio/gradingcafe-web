# Grading Café – App (Android & iOS)

Gebaut mit **Capacitor 8** (Android-Ziel-API 36, iOS mit Swift Package Manager, nur iPhone). Der App-Inhalt ist das Spiel aus `../spiel/` (wird beim Sync nach `www/` kopiert).

## Wichtige Daten (für jedes Update gleich lassen!)

| Was | Wert |
|---|---|
| Paketname / Bundle-ID | `de.gradingcafe.spiel` |
| App-Name | Grading Café |
| Android-Projekt | `app/android/` (Version in `android/app/build.gradle`: `versionCode` bei jedem Update +1, `versionName`) |
| iOS-Projekt | `app/ios/App/` (Version in Xcode/`Info.plist`: `CFBundleShortVersionString`, Build-Nummer +1) |
| Icons & Splash (Quelle) | `app/assets/` → neu erzeugen mit `npm run assets` |
| Ausrichtung | fest Hochformat (AndroidManifest + Info.plist) |
| Zurück-Taste | Android-Zurück → `GC_ZURUECK()` in `spiel/index.html`: voriger Reiter, voriges Fenster, Pause; im Hauptmenü geht die App in den Hintergrund |
| Signatur-Schlüssel (Android) | `grading-cafe-upload.jks`, Alias `upload` – liegt NICHT im Repo (öffentlich!). Bei Jason gespeichert + in Codemagic als Keystore `grading_cafe_upload` |
| Builds | Codemagic, Datei `codemagic.yaml` im Repo-Hauptordner: Workflows `android-release` (AAB) und `ios-release` (IPA → App Store Connect, API-Schlüssel „Kratzbaum ASC“) |
| Versionsnummer | `VERSION_NAME` in `codemagic.yaml`; Build-Nummer zählt Codemagic automatisch hoch |
| Store-Name | Grading Café: Karten & Kaffee (kostenlos; ab 1.1.0 freiwillige Video-Werbung, Ko-fi nur im Web) |

## Ablauf bei einem Spiel-Update

1. Neues Spiel nach `spiel/index.html` (und in `spiel/sw.js` die CACHE-Version hochzählen)
2. Im Ordner `app/`: `npm install` (einmalig) und `npm run sync`
3. Versionsnummern erhöhen (siehe oben) und bauen (z. B. über Codemagic)

## Werbung (ab Version 1.1.0, 21.11.2026)
- Nur **freiwillige Belohnungsvideos** (AdMob, Konto jasonwuehrpayment@gmail.com): im Fenster „Grading Café unterstützen“ und an der Kaffeemaschine („📺 Gratis-Kaffee per Video“).
- Belohnung: **1 Gratis-Kaffee** – der nächste zubereitete Kaffee verbraucht keinen Vorrat, der Kunde zahlt trotzdem. Höchstens 10 pro Spieltag (`GC_FREE_PER_DAY`).
- Plugin `@capacitor-community/admob`. IDs eintragen an drei Stellen:
  - Belohnungs-Anzeigenblöcke: `GC_ADMOB` in `spiel/index.html`
  - Android-App-ID: `app/android/app/src/main/AndroidManifest.xml` (`com.google.android.gms.ads.APPLICATION_ID`)
  - iOS-App-ID: `app/ios/App/App/Info.plist` (`GADApplicationIdentifier`)
- Werbe-ID-Berechtigung `com.google.android.gms.permission.AD_ID` ist im Manifest. In der Play Console: App-Inhalte → „Enthält Werbung: Ja“ und Werbe-ID „Ja – Werbung“. Bei Apple: Datenschutzangaben um Werbedaten ergänzen.
- `app-ads.txt` liegt auf nounnounstudio.github.io (gleicher Publisher).

## Version 1.1.0 – Gratis-Kaffee per Video (eingereicht 22.11.2026)
- AdMob: Android-App `ca-app-pub-9006391586189713~3097388197`, Belohnung `/9471224851`; iOS-App `~8036347545`, Belohnung `/5410184208`
- Google Play: Release 7 (1.1.0) im geschlossenen Test Alpha eingereicht
- iOS 1.1.0 (Build 3) bei Apple eingereicht
- Workflow `.github/workflows/aab-transfer.yml` holt bei Bedarf ein Codemagic-App-Bundle über einen öffentlichen Link (nur für den Upload-Weg genutzt)

## Version 1.1.1 – neue Store-Bilder (6.12.2026)
- Neue Werbe-Screenshots mit Überschrift und Handyrahmen: `store/screenshots-2026-12/` (iphone 1206×2622, ipad 2064×2752, play 1080×1920; de und en, je 6)
- Erzeugt mit `store/tools/compose_gc.py` aus den Rohaufnahmen in `store/de|en/iphone63/`
- Hochladen bei Apple über den Workflow `store-shots.yml` im Repo `pflanzenstube` (app=6835584559)
- `codemagic.yaml`: VERSION_NAME 1.1.1 (am Spiel selbst nichts geändert)
- iOS 1.1.1 (Build 4, Codemagic-Lauf 3) am 6.12.2026 mit 6 neuen iPhone-Bildern je Sprache (Set APP_IPHONE_61) bei Apple eingereicht. Ein iPad-Set gibt es im Eintrag nicht.
- Google Play: Bilder noch die alten (App im geschlossenen Test). Neue liegen als `play-de-*.jpg` / `play-en-*.jpg` bereit.

## Unity Ads auf dem iPhone (7.12.2026, Version 1.1.1 Build 5)
- Unity springt beim Belohnungsvideo (Gratis-Kaffee) ein, wenn AdMob kein Video hat. Konto: jasonwuehrpayment, Organisation 9072485219295, Projekt „Grading Cafe“. Game ID iOS `800459044`, Platz `BP_Rewarded_iOS` (`BP_Interstitial_iOS` ist angelegt, wird nicht benutzt).
- IDs stehen in `spiel/index.html` (`GC_UNITY`, direkt unter `GC_ADMOB`).
- iOS: Swift-Plugin `KKUnityAdsPlugin` und `NounViewController` am Ende von `app/ios/App/App/AppDelegate.swift`; `Main.storyboard` startet mit `NounViewController`; `Info.plist` hat Unitys SKAdNetwork-ID. Das Unity-SDK (4.22.0, feste Prüfsumme) lädt Codemagic bei jedem iOS-Bau und hängt es mit `app/tools/add-unity-ads.rb` ins Xcode-Projekt (Schritt „Unity Ads SDK laden und einbinden“ in `codemagic.yaml`).
- Android hat noch kein Unity.
- Die wartende Version 1.1.1 (Build 4, nur neue Bilder) wird durch Build 5 mit Unity ersetzt.
- 7.12.2026: iOS 1.1.1 Build 5 (mit Unity) an die Version gehängt und neu eingereicht; Build 4 wurde dafür zurückgezogen. Datenschutz auf gradingcafe.de (Abschnitt 7a) beschreibt jetzt die freiwilligen Werbevideos. Offen: Apples App-Datenschutzangaben um Unity ergänzen.

## Version 1.2.0 – Korrekturen und freiwillige Statistik (eingereicht 31.12.2026)
- Enthält: Bewertungsanfrage, alle Korrekturen aus `qa-2026-12-30`, Menü im Querformat ohne Abschneiden, Tageskarte deckend.
- Freiwillige Statistik (Firebase Analytics, Projekt `noun-studio-spiele` unter nounnounstudio@gmail.com): `GCSTAT` in `spiel/index.html`, Wahl in `gc_settings.stat` (1 ja, 2 nein). Frage im Hauptmenü ab Spieltag 2, Schalter in den Einstellungen, nur in der App. Ereignisse: `tag_fertig`, `erfolg`, `gratis_kaffee`. Ohne Werbe-ID (iOS: `packageTraits` in `capacitor.config.json`, Android: Metadaten im Manifest).
- iOS: volle SKAdNetwork-Liste (47) in der Info.plist, beim Bau frisch ergänzt (`app/tools/skadnetwork.py`).
- Test: `cd app && npm run www && python3 test/statistik_test.py de,en`
- Firebase-Apps angelegt: Android `1:231288418595:android:727d70a8f5003f35195c96`, iPhone `1:231288418595:ios:656189adcb63dd57195c96`. Dateien: `app/firebase/`.
- Google Play: 1.2.0 (Versionscode 8) im geschlossenen Test (alpha) eingereicht, über Zweig `play-gradingcafe` im Repo Kratzbaum-Krawall.
- Apple: 1.2.0 Build 6 eingereicht, WAITING_FOR_REVIEW. Abläufe `ios-status`, `ios-store-entwurf`, `ios-einreichen` in `codemagic.yaml`, Angaben in `app/store/`.
- Datenschutzangaben in beiden Stores geprüft: Analyse und Werbung waren schon angegeben, nichts geändert.
- gradingcafe.de und Browserspiel: live seit 31.12.2026. `main` = Webseite live, deshalb Updates immer erst auf einem Zweig vorbereiten.
- Werbezeile in der Beschreibung berichtigt (Apple). **Offen bei Google Play:** Beschreibung (de, en) sagt noch „ohne Werbung“. Das Dienstkonto darf den Store-Eintrag dieser App nicht ändern, also in der Play Console von Hand.
