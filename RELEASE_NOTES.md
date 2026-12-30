## 1.14-test — volledige en efficiënte artikelhistorie

**Grote wijziging.**

**Technisch beheer**

- Alle twaalf regelingen hebben nu een eenmalig gecontroleerde, volledige basis van officiële regelingversies voor de artikelsgewijze wijzigingshistorie.
- De dagelijkse controle leest per regeling alleen de officiële versiecatalogus. Alleen wanneer een versie verandert, wordt één volledige regelingtekst opgehaald en vergeleken.
- De build stopt bij onverklaarde gaten in de artikeldekking. Officieel aangekondigde, maar nog niet geldende artikelen zijn afzonderlijk en controleerbaar vastgelegd met bron- en ingangsgegevens.

## 1.13b-test — herstel officiële artikelhistorie bij bronuitval

**Technisch herstel.**

**Technisch beheer**

- Is Wetten.nl tijdens een testbouw tijdelijk onbereikbaar, dan gebruikt de bouw alleen de complete, eerder geverifieerde vergelijking van officiële artikelteksten.
- Een lege, oude of ongeverifieerde historie blijft een buildfout; een inhoudelijke fout wordt dus niet door de fallback gemaskeerd.

## 1.13a-test — herstel browser-smoketest

**Technisch herstel.**

**Technisch beheer**

- Bij twee gelijktijdige startmeldingen sluit de browser-smoketest eerst de zichtbare versiemelding en controleert en sluit daarna de melding over nieuwe regels via de zichtbare OK-knop.

## 1.13-test — uitbreiding regelingcatalogus

**Grote wijziging.**

**Voor gebruikers**

- Vijf aanvullende regelingen zijn nu doorzoekbaar: het Invoeringsbesluit en de Invoeringsregeling Omgevingswet, het Besluit bodemkwaliteit, de Regeling bodemkwaliteit 2022 en de Regeling beoordeling reinigbaarheid grond.
- De artikelsgewijze toelichting van deze regelingen wordt uit de officiële bron opgebouwd en gecontroleerd.

**Technisch beheer**

- Bronophaal, grafiekbouw, wijzigingshistorie en NvT gebruiken dezelfde regelingcatalogus. Oudere officiële NvT-opmaak wordt herkend en dubbele juridische sleutels worden binnen hun juridische context gecontroleerd.
- De verplichte browser-smoketest controleert en sluit de melding over nieuwe regels via de zichtbare OK-knop voordat de echte zoekhandeling met Enter wordt beproefd.

## 1.12a-test — actuele toelichting graven in bodem

**Functionele verbetering.**

- De toelichting bij de actuele BAL-regels voor graven in bodem verwijst nu naar Staatsblad 2026, 164.
- Dit geldt voor de artikelen 4.1219 tot en met 4.1230 van paragraaf 4.119.

**Technisch beheer.**

- Een wijzigingsnota wordt alleen gepubliceerd na een unieke officiële bronpassage, een expliciete juridische scope en een regressiecontrole.
- Oude of niet-geregistreerde bronbestanden stoppen de bouw voortaan voordat ze kunnen worden gepubliceerd.
- Bronophaal, grafiekbouw en NvT gebruiken voortaan dezelfde regelingcatalogus; een ontbrekende registratie stopt de testbouw.
- Herstel van de publicatiestap: de vroege clientcontrole verwacht geen bronbestand dat pas in een latere workflowstap wordt opgehaald.

## 1.11-test — regelinghistorie per regeling

**Functionele verbetering.**

- De wijzigingshistorie is gegroepeerd per regeling.
- Binnen elke regeling staat de nieuwste officiële publicatie bovenaan.

**Technisch beheer.**

- De browser-smoketest wacht aantoonbaar tot een regelingwissel volledig in het scherm is verwerkt.

## 1.10a-test — herstel zoekindexwissel

**Technisch herstel.**

- De zoekindex wisselt nu altijd mee wanneer een andere regeling wordt gekozen.
- Herstelt de preproductie-browsertest voor een artikel buiten de startregeling.

## 1.10-test — status van officiële wijzigingen

**Functionele verbetering.**

- De wijzigingshistorie maakt duidelijk onderscheid tussen regels die al gelden, op een toekomstige datum ingaan en publicaties waarvan de inwerkingtreding nog niet is vastgesteld.

**Technisch beheer**

- Een tijdelijke netwerkstoring bij een nieuwe bron houdt de eerder gecontroleerde historie intact.

## 1.9-test — feitelijke regelinghistorie

**Functionele verbetering.**

- De knop **Wijzigingshistorie** toont nu per huidige regeling de gecontroleerde officiële publicaties.
- Per vermelding staan uitsluitend het Staatsblad- of Staatscourantnummer, de publicatiedatum, de inwerkingtredingsdatum en het bronnummer daarvan.
- Verwijderde officiële publicaties worden niet als regelgevingwijziging getoond.

## 1.4r-test — betrouwbare favorieten en zoekgeschiedenis

- Vernieuwt na een online favorietenwijziging ster, favorietenlijst en artikelweergave samen.
- Slaat zoekgeschiedenis en de bijbehorende instelling per omgeving op, met eenmalig behoud van bestaande testgeschiedenis.

## 1.4q-test — gerichte wijzigingsmeldingen

- Toont het opstartvenster alleen bij een expliciet gemarkeerde gebruikerswijziging.
- Houdt technische en beheerwijzigingen wel in de historie, zonder een onnodige opstartmelding.

## 1.4p-test — omgevingsgebonden wijzigingsmeldingen

- Slaat de keuze voor wijzigingsmeldingen op met de naam van de actieve omgeving.
- Houdt test- en productievoorkeuren ook in de browseropslag strikt gescheiden.

## 1.4o-test — wijzigingen bij nieuwe versie

- Vraagt bij een nieuw versienummer of de korte wijzigingssamenvatting mag worden getoond.
- Toont de bijbehorende releasenotities op verzoek en onthoudt de keuze per browser.
- Biedt de mogelijkheid om wijzigingsmeldingen bij toekomstige versies niet meer te tonen.

## 1.4i-test — neutrale gedeelde stijlopmerking

- Vervangt de laatste testmarkering in gedeelde CSS door een neutrale opmerking.

## 1.4h-test — omgevingsgebonden vaste teksten

- Gebruikt vaste plaatsaanduidingen voor de zichtbare omgeving en favorietenopslag.
- Controleert dat een gebouwde site geen onvervangen omgevingsplaatsaanduidingen bevat.

## 1.4g-test — bezoekcijfers onder Over

- Toont onder Over de bezoeken en unieke bezoekers van de laatst volledig afgesloten maand.
- Gebruikt een tijdzone-onafhankelijke maandberekening, ook in Beheer.

## 1.4f-test — vaste omgevingsscheiding

- Bundelt alle Supabase-koppelingen in `app-config.js`.
- Blokkeert testpublicaties zodra een databaseadres of openbare sleutel buiten die configuratie staat.

## 1.4e-test — bezoekoverzicht afgelopen maand

- Toont in Beheer één compact overzicht voor de laatste volledige kalendermaand.
- Geeft alleen bezoeken en unieke bezoekers weer; de lopende maand blijft buiten beeld.

## 1.4d-test — leesbare externe verwijzingen

- Toont waar beschikbaar de regelingsnaam in plaats van een technische BWB-code.
- Voegt de Monumentenwet 1988 toe aan het externe-verwijzingenregister.

## 1.4c-test — volledige Help-pagina

- Neemt de actuele Help-pagina mee in de testrelease.
- Legt online favorieten, herstelcodes, bewaartermijn en privacy uit.
- Herstelt de centrale versieplaatsaanduiding op de Help-pagina.

## 1.4b-test — herstel Invoeringswet en bouwblokkade

- Herstelt de bronidentiteit van de Invoeringswet Omgevingswet: `BWBR0043660` uit de officiële XML-kop is altijd leidend.
- Blokkeert een onvolledige bouw voordat een publicatie kan worden voorbereid.
- Voegt een afzonderlijke controle toe voor de bronidentiteit van de Invoeringswet.

## 1.4a-test — responsieve indeling en herstel testbuild

- Zet de navigatie, het resultaat en het aanvullende materiaal op kleinere schermen onder elkaar.
- Herstelt de werkruimtecontrole: GitHub mag de testbron in een andere mapnaam uitchecken.

## 1.4-test — centrale versiesturing en robuuste laadcontrole

- Alle vaste pagina's krijgen hun zichtbare versienummer en cacheversie uit dezelfde bron: `VERSION`.
- De laadmelding en de pre-productiesmoketest gebruiken het werkelijke aantal geconfigureerde regelingen.
- Daardoor kan een toevoeging van een regeling niet meer ongemerkt leiden tot een oud versienummer of een foutieve 6/6-controle.

## 1.3e-test — 23 oktober 2026

**Promotiecontrole.**

- Vergelijkt de volledige functionele interface met test en negeert uitsluitend toegestane omgevingsgegevens.

## 1.3d-test — 23 oktober 2026

**Promotiecontrole.**

- Vergelijkt alleen functionele inhoud; omgevingsconfiguratie en regelafbrekingen zijn toegestaan.
- Blokkeert productie wanneer de functionele kandidaat uit test afwijkt.

## 1.3c-test — 23 oktober 2026

**Test- en promotiebeveiliging.**

- Controleert bron, releasegegevens en de samengestelde testpublicatie op versie- en omgevingsscheiding.
- Publiceert een promotiekandidaat met functionele vingerafdruk voor gecontroleerde overdracht naar productie.
- Herstelt de geldige JSON-opmaak van de releasenotities.

## 1.3b-test — 23 oktober 2026

**Testfunctie.**

- Herstelcodes kunnen vanuit Favorieten worden ingevoerd en na toestemming in de huidige browser worden bewaard.
- De getoonde herstelcode kan naar het klembord worden gekopieerd.

## 1.3a-test — 23 oktober 2026

**Herstelrelease.**

- Een herstelcode kan direct naar het klembord worden gekopieerd.
- De testdatabasefuncties voor online favorieten gebruiken het juiste Supabase-extensieschema.

## 1.3-test — 23 oktober 2026

**Testfunctie.**

- Favorieten worden anoniem online opgeslagen met een herstelcode; de code wordt alleen na toestemming in de browser bewaard.
- Online favorieten vervallen na één jaar zonder gebruik.

## 1.2-test — 23 oktober 2026

**Kleine correctie.**

- Verwijdert de niet-beschikbare openbare GitHub-link uit het opmerkingenvenster. Opmerkingen blijven via het ingebouwde formulier beschikbaar.

## 1.1k-test — 22 oktober 2026

**Testherstel.**

- Herstelt de Assemble-stap van de testpublicatie. De releasepagina wordt weer afzonderlijk opgebouwd vanuit het centrale versienummer.
## 1.1j-test — 22 oktober 2026

**Testcorrectie.**

- De opmerkingenstatus **Testfase** uit Supabase wordt ongewijzigd en met een eigen markering weergegeven.
## 1.1i-test — 22 oktober 2026

**Testverbetering en herstel.**

- Artikelen die in kolom 2 zichtbaar zijn, kunnen rechtstreeks als favoriet worden bewaard of verwijderd.
- De startcontrole accepteert geldige opvolgende testversies; versie, pagina en cacheverwijzingen worden vanuit één bron voorbereid.
- De preproductie-rooktest controleert de exacte gepubliceerde commitversie en probeert opnieuw tijdens de verspreiding van GitHub Pages.
## 1.1h-test — 22 oktober 2026

**Testcorrectie.**

- Terugverwijzingen vanuit dezelfde bronregeling worden per bronartikel samengevat, met een teller voor het aantal vindplaatsen.
- Iedere vindplaats is afzonderlijk klikbaar en opent de juiste bron in kolom 3.
- Herstelt de selectie van externe verwijzingen bij gefilterde contextresultaten.
## 1.1g-test — 22 oktober 2026

**Testcorrectie.**

- Favorieten in test worden opgeslagen onder een eigen browsersleutel en kunnen productie niet langer overschrijven of wissen.

## 1.1f-test — 20 oktober 2026

**Testverbetering.**

- Testconfiguratie, versie en test-Supabase staan centraal in pp-config.js.
- De start controleert de testconfiguratie en kritieke schermonderdelen; de publicatie controleert daarnaast kritieke startfuncties en voorkomt een productiekoppeling in de testcode.

## 1.1e-test — 19 oktober 2026

**Testherstel.**

- Herstelt de testsite naar de bestaande test-Supabase-koppeling voor opmerkingen, Q&A en beheer.
- De Cloudflare D1-proef is buiten gebruik gesteld. De afzonderlijk aangemaakte database blijft onaangeroerd.

## 1.1b-test — 19 oktober 2026

**Testwijziging.**

- Interne terugverwijzingen worden per bronparagraaf samengevat. Ook verwijzingen naar hoofdstukken, afdelingen en bijlagen worden geïndexeerd.

## 1.1a-test — 15 oktober 2026

**Testcorrectie.**

- Een selectie in kolom 1 synchroniseert kolom 3 direct met de terugverwijzingen van het gekozen onderdeel.

## 1.1-test — 15 oktober 2026

**Testwijziging.**

- Terugverwijzingen verwerken nu ook interne juridische tekstverwijzingen. Daardoor verschijnt Bal artikel 3.29 bij Bal paragraaf 4.98 in kolom 3.

## 1.01y-test — 15 oktober 2026

**Testwijziging.**

- Kolom 3 toont bij een geopende paragraaf directe terugverwijzingen naar die paragraaf of subparagraaf, gescheiden van verwijzingen naar de artikelen daarbinnen.

## 1.01x-test — 15 oktober 2026

**Testwijziging.**

- Kolom 3 onderscheidt nu terugverwijzingen binnen dezelfde regeling van verwijzingen vanuit de andere opgenomen regelingen.

## 1.01t-test — 2026-10-13

**Testwijziging.**

- De favorietendropdown blijft een overlay, maar toont favorieten compact op één regel met regeling en onderdeel. Het volledige pad staat als toelichting bij aanwijzen.

## 1.01s-test — 2026-10-13

**Testwijziging.**

- Tabelverwijzingen binnen een zichtbaar bijlageoverzicht zijn gewone tekst. De bijbehorende tabel krijgt een duidelijk opschrift, zoals **Tabel A.7**.

## 1.01r-test — 2026-10-12

**Testwijziging.**

- De regelingkeuze toont alleen de regelingnaam. Via de i-knop zijn de laatste officiële versie en de officiële versiehistorie bereikbaar.
- Artikelen krijgen een knop Historie (n). De afzonderlijke historiepagina toont alleen officiële wijzigingsmomenten en bekendmakingen; dagelijkse controles tellen niet mee.
- Tekstverwijzingen naar herkenbare bijlagetabellen, zoals 	abel A.7, zijn binnen dezelfde bijlage klikbaar. De toepassing springt naar de gemarkeerde tabel; tabelvervolgen worden als één juridische tabel behandeld.
# Versiehistorie
## 1.01q-test — 6 oktober 2026

**Testwijziging.**

- Favorieten bestaan uitsluitend uit bewaarde onderdelen van regelingen; losse zoekopdrachten worden niet meer bewaard.
- Een onderdeel kan vanuit kolom 1 of een zoekresultaat worden bewaard en opent vanuit Favorieten rechtstreeks op die juridische plaats.

## 1.01p-test — 6 oktober 2026

- Verwijzingen vanuit de XML naar een van de zes opgenomen regelingen worden als volledige klikbare tekst weergegeven.
- Een verwijzing naar een artikel opent dat artikel in kolom 2; verwijzingen naar een hoger niveau openen het overzicht van de betreffende regeling.
- Deze herstelactie vervangt de eerdere weergave waarbij alleen een klein informatie-symbool klikbaar was.
## 1.01m-test — 2 oktober 2026

**Testuitgave.**

- Het venster Opmerkingen biedt een openbare route voor technische reacties via een vooraf ingevuld GitHub Issue.
- De gebruiksketen en de consistente, rechtstreekse artikelweergave in kolom 2 staan ter beoordeling.
- De beveiligde e-mailmelding voor nieuwe opmerkingen is voorbereid; activering vereist nog de testconfiguratie in Supabase en bij de e-maildienst.

## 0.01 — 17 september 2026

**Grote wijziging.** Eerste beheerde GitHub Pages-uitgave met versiebeheer.

- Zoekresultaten volgen de juridische structuur van hoofdstuk tot en met artikel en onderdeel.
- Verwijzingen naar tabellen zijn zichtbaar en openen de gekoppelde tabel.
- Bezoekers kunnen opmerkingen plaatsen; een beheerder kan de status bijwerken.
- De technische basis is afkomstig uit de zelfstandige V550-uitgave.

## 0.02 — 2026-09-17

**Grote wijziging.**

- Dagelijkse controle en publicatie van officiële KOOP/BWB-wetteksten.
- De opmerking over actuele wetteksten is opgelost.

## 0.02a — 2026-09-17

**Kleine wijziging.**

- Doorgevoerde opmerkingen tonen nu een korte toelichting voor bezoekers.

## 0.03 — 2026-09-17

**Grote wijziging.**

- Iedere officiële externe XML-verwijzing is nu als link beschikbaar.
- Verwijzingen naar de zes opgenomen regelingen openen gericht in kolom 2; overige Nederlandse regelingen openen op Wetten.nl en Europese regelgeving op EUR-Lex.
- De build maakt een beheeroverzicht van Nederlandse, Europese en overige externe bronnen.

## 0.03a — 2026-09-17

**Kleine wijziging.**

- Externe verwijzingen tonen regelingnamen waar beschikbaar en een duidelijke aanwijzing voor openen in een nieuw tabblad.

## 0.03b — 2026-09-17

**Kleine wijziging.**

- Bijlageverwijzingen naar de Seveso-richtlijn openen nu de officiële EUR-Lex-bron in een nieuw tabblad.

## 0.03c — 2026-09-17

**Kleine wijziging.**

- Europese CELEX-verwijzingen openen voortaan als Nederlandse HTML-pagina op EUR-Lex.

## 0.04 — 2026-09-17

**Grote wijziging.**

- Kolom 3 toont nu officiële terugverwijzingen vanuit de zes opgenomen regelingen naar het geselecteerde artikel.
- Een aangeklikt verwijzend artikel opent in kolom 3, terwijl het geselecteerde artikel zichtbaar blijft in kolom 2.

## 0.05 — 2026-09-17

**Grote wijziging.**

- Terugverwijzingen tonen nu ook inhoudelijke bronfragmenten buiten artikelen, waaronder tabellen en bijlagen.
- Bij BAL artikel 4.421 opent de relevante tabel uit bijlage VII van het BKL in kolom 3.
- Tabelteksten blijven binnen hun cellen; bezoekers kunnen kolombreedtes met de muis aanpassen en die voorkeur wordt lokaal onthouden.

## 0.1 beta — 2026-09-21

**Grote wijziging.**

- De Help-knop opent nu een zelfstandige, bewerkbare help-pagina in een nieuw tabblad.
- De help-pagina beschrijft zoeken, navigatie, verwijzingen, tabellen, opmerkingen, instellingen en actualiteit.

## 0.1 beta a — 2026-09-21

**Kleine wijziging.**

- Helppagina visueel verbeterd en de twee zoekroutes duidelijker uitgelegd.

## 0.1 beta b — 2026-09-21

**Kleine wijziging.**

- Helppagina hersteld zodat de kop volledig zichtbaar is en de pagina normaal kan scrollen.
- Tabelweergave robuuster gemaakt voor bron-tabellen met een afwijkend kolomaantal.

## 0.11 beta — 2026-09-21

**Grote wijziging.**

- Verwijzingen naar bijlagen met een toevoeging openen nu de exacte bijlage.
- Verwijzingen naar normen openen de officiële normregel uit Bijlage II van de Omgevingsregeling.
- Officiële illustraties worden tijdens de Pages-build opgehaald en opgenomen.

## 0.11 beta a — 2026-09-21

**Kleine wijziging.**

- De illustratiedownload probeert tijdelijke verbindingsproblemen opnieuw, zodat de Pages-bouw betrouwbaar afrondt.

## 0.11 beta b — 2026-09-21

**Kleine wijziging.**

- Bij normen opent de vermelde website van de uitgever in een nieuw tabblad.
- Met terug- en vooruitpijlen kan het bewandelde kruimelpad worden doorlopen.

## 0.11 beta c — 2026-09-21

**Kleine wijziging.**

- Webadressen in de uitgeverskolom van Bijlage II openen nu de website van de uitgever in een nieuw tabblad.

## 0.11 beta d — 2026-09-21

**Kleine wijziging.**

- De helppagina scrolt weer als volledige pagina; in de zoeker blijven alleen de drie kolommen scrollen.
- Het overzicht van opmerkingen is weer bereikbaar via de navigatie.
- De toepassing vermeldt nu dat zij vrij gebruikt mag worden en dat feedback welkom is.

## 0.11 beta e — 2026-09-21

**Kleine wijziging.**

- De rustige leefomgevingillustratie is als vaste, subtiele beeldsignatuur in de bestaande kopruimte toegevoegd zonder de lay-out te wijzigen.

## 0.12 beta — 2026-09-21

**Grote wijziging.**

- Externe EU-verwijzingen, inclusief bijlagen, worden betrouwbaar naar de Nederlandse EUR-Lex-bron geleid.
- Een geautomatiseerde controle signaleert ontbrekende CELEX-koppelingen vóór publicatie.
- Tijdelijk niet bereikbare officiële illustraties blokkeren de Pages-publicatie niet meer.

## 0.12 beta a — 2026-09-21

**Kleine wijziging.**

- De rustige leefomgevingillustratie is duidelijk zichtbaar in de bestaande kop van de zoeker en de helppagina, zonder lay-outwijziging.

## 0.12 beta b — 2026-09-21

**Kleine wijziging.**

- De vaste kop van de zoeker gebruikt nu dezelfde blauw-groene beeldtaal als de helppagina, zonder lay-outwijziging.

## 0.12 beta c — 2026-09-21

**Kleine wijziging.**

- De kop biedt nu voldoende ruimte voor de horizonillustratie onder de bediening.
- Alle pop-upvensters gebruiken dezelfde blauw-groene kopstijl als Help.

## 0.2 beta — 2026-09-23

**Grote wijziging.**

- Een aparte pagina met officiële toelichtingen is toegevoegd per geselecteerde regeling, buiten de gewone zoekindex.
- De zes oorspronkelijke toelichtingen zijn opgenomen met verwijzingen naar de officiële publicaties.
- De kop biedt ruimte voor de illustratie en alle pop-upvensters gebruiken dezelfde vormgeving.

## 0.2a beta — 2026-09-23

**Kleine wijziging.**

- Het venster Over vermeldt Henry Hiltjesdam en de versie 0.2a beta.

## 0.2b beta — 2026-09-23

**Kleine wijziging.**

- De knop Naar de zoeker is verwijderd uit de afzonderlijke pagina met nota’s van toelichting.

## 0.3 beta — 2026-09-23

**Grote wijziging.**

- Memories van toelichting worden lokaal opgebouwd en binnen de applicatie weergegeven, buiten de gewone zoekindex.
- De knop Oorspronkelijk document opent de gekozen regeling op wetten.nl in een nieuw tabblad.

## 0.3a beta — 2026-09-23

**Kleine wijziging.**

- Kolom 2 heeft terug, vooruit, reset en een teller voor de sessiegeschiedenis.
- Reset keert terug naar de startregeling en leegt kolom 2 en 3.
- De bediening heet Memorie van toelichting.

## 0.3b beta — 2026-09-23

**Kleine wijziging.**

- Kolom 2 toont bij hoofdstukken, afdelingen en paragrafen alleen een overzicht van klikbare onderdelen.
- De volledige wetsinhoud verschijnt pas bij het openen van een artikel.

## 0.3c beta — 2026-09-23

**Kleine wijziging.**

- De lokale Memorie van toelichting opent bij NOTA VAN TOELICHTING en toont de officiële inhoudsopgave als klikbare links.

## 0.3d beta — 2026-09-23

**Kleine wijziging.**

- De inhoudsopgave van iedere lokale Memorie van toelichting wordt tijdens de publicatie uit de officiële tabel gelezen.
- Een klik opent het gekozen onderdeel, inclusief paragraafnummer, omschrijving en paginanummer, in het document.

## 0.3e beta — 2026-09-24

**Kleine wijziging.**

- De Memorie van toelichting bevat een waarschuwing dat aan de presentatie van de inhoud wordt gewerkt.
- De knop Originele PDF-versie opent per regeling de officiële PDF in een nieuw venster.

## 0.3f beta — 2026-09-24

**Kleine wijziging.**

- Zoekresultaten kunnen afzonderlijk met een ster als favoriet worden bewaard.
- Een favoriet resultaat opent later direct het bijbehorende artikel.

## 0.3g beta — 2026-09-24

**Kleine wijziging.**

- Opmerkingen zijn samengebracht in één overzicht met een knop voor een nieuwe opmerking.

## 0.3h beta — 2026-09-24

**Kleine wijziging.**

- Externe EU-verwijzingen met een bijlage openen als één volledige Eur-Lex-link.

## 0.4 beta — 2026-09-24

**Grote wijziging.**

- Beheerreacties uit Supabase worden zichtbaar bij de bijbehorende opmerking.

## 0.5 beta — 2026-09-25

**Grote wijziging.**

- Q&A-pagina met beheerbare vragen en antwoorden toegevoegd.
- Algemene statusopzoektabel voor opmerkingen toegevoegd.
- Regelingen tonen de datum van de laatst geïmporteerde versie en registerattenties worden in kolom 3 getoond.

## 0.6 beta — 2026-09-25

**Grote wijziging.**

- Bijlagen tonen geen dubbel samengevoegde tekst meer en bron-tabellen zijn per kolom verstelbaar.
- Opmerkingen zijn gescheiden in actuele opmerkingen en historie; geen actie nodig verhuist na tien dagen.
- Interne verwijzingen gebruiken een informatieknop en openen de gekoppelde regeling in kolom 2.

## 0.7 beta — 2026-09-25

**Grote wijziging.**

- Tabellen worden nu als volledig bronraster opgebouwd; samengevoegde cellen blijven op hun juiste positie.
- Brede bron-tabellen behouden een leesbare breedte en zijn horizontaal verschuifbaar en per kolom verstelbaar.
- De build controleert voortaan alle tabellen uit de zes regelingen op een geldig raster.

## 0.7d beta — 2026-09-28

**Kleine wijziging.**

- Herstelt de standaardregeling bij het opstarten en het zoeken na een regelingwissel.
- Maakt de registratie van een Pages-release opnieuw uitvoerbaar zonder dubbele versieconflicten.

## 0.7f beta — 2026-09-28

**Kleine wijziging.**

- Zoekresultaten tonen elk artikel één keer; het label geeft het aantal gevonden teksttreffers weer.
- Bij een aannemelijke typefout verschijnt een klikbare spellingssuggestie.
- Nieuwe opmerkingen gebruiken weer automatisch de standaardstatus uit de opmerkingenadministratie.
## 0.7e beta — 2026-09-28

**Kleine wijziging.**

- Verwijdert de instelling voor een voorkeursregeling.
- De toepassing start en reset voortaan altijd met het Besluit activiteiten leefomgeving (BAL).


## 1.0 — 2026-09-29

**Grote wijziging.**

- Eerste stabiele productierelease van Omgevingswet Zoeker.
- Bezoekmetingen zijn privacyvriendelijk toegevoegd: aantallen bezoeken en unieke bezoekers per week en maand.


## 1.01a — 2026-09-30

**Kleine wijziging.**

- Zoeken werkt met betekenisvolle losse woorden; woordvolgorde en verbindingswoorden zijn niet meer bepalend.
- Exacte woordgroepen en woorden die dicht bij elkaar staan worden hoger getoond.
- Typefoutsuggesties werken per woord in een zoekopdracht.


## 1.01b — 2026-09-30

**Kleine wijziging.**

- De zoekfunctie herkent veelvoorkomende Nederlandse woordstammen, waaronder enkelvoud en meervoud.
- De zoekopdracht blijft exact en juridisch gericht: alleen overeenkomende woorden of woordstammen tellen mee.


## 1.01c — 2026-09-30

**Kleine wijziging.**

- De helppagina beschrijft de actuele zoekwijze met losse woorden, vrije woordvolgorde en woordstammen.
- Verouderde informatie over een standaardregeling is verwijderd.

## 1.01d — 2026-09-30

**Kleine wijziging.**

- De knop Regels op de kaart opent de officiële locatiegebonden regels in een nieuw tabblad.
- Het opslaan van openbare opmerkingen is robuuster gemaakt en de databaseherstelling is als migratie vastgelegd.

## 1.01e — 2026-09-30

**Kleine wijziging.**

- De knop Regels op de kaart staat in de vaste kop direct rechts van Home.

## 1.01f — 2026-09-30

**Kleine wijziging.**

- Regels op de kaart vraagt eerst om een gemeente en opent daarna de officiële kaart voor die gemeente of opgegeven locatie.
- De gekozen gemeente en locatie worden alleen lokaal in de browser onthouden.

## 1.01g — 2026-09-30

**Kleine wijziging.**

- Regels op de kaart opent rechtstreeks de officiële locatiekiezer; er worden geen gemeente- of adresgegevens in de verwijzing verwerkt.
- De knop gebruikt een herkenbare groen-oranje kaartstijl in de bestaande kop.

## 1.01h — 2026-09-30

**Kleine wijziging.**

- Regels op de kaart opent rechtstreeks de officiële locatiekiezer in een nieuw tabblad.
- De niet-functionele gemeentekeuze is verwijderd.

## 1.01i — 2026-09-30

**Kleine wijziging.**

- Zoeksuggesties beoordelen volledige woordcombinaties op juridische resultaten en titels.
- Typefouten zoals opsan gevaarliken stoffen leiden naar opslaan gevaarlijke stoffen.

## 1.01j — 2026-09-30

**Kleine wijziging.**

- Typefoutcontrole verwijderd om de zoektijd voorspelbaar en snel te houden.

## 1.01k — 2026-10-01

**Kleine wijziging.**

- Zoeken versneld; typefoutcontrole en woordvormherkenning verwijderd voor exacte resultaten.

## 1.01l — 2026-10-01

**Kleine wijziging.**

- Zoekinstructie verduidelijkt en direct onder het zoekveld geplaatst.

## 1.01n-test — 2026-10-05

**Testwijziging.**

- Kolom 3 verzamelt bij een geopend onderdeel de verwijzingen uit andere opgenomen regelingen naar de artikelen die in kolom 2 zichtbaar zijn.
- De vindplaatsen zijn gegroepeerd per bronartikel en blijven aanklikbaar.
- Hersteld: zichtbaar versienummer, cacheverwijzingen en de Q&A-koppeling gebruiken uitsluitend de testomgeving.

## 1.01o-test — 2026-10-06

**Testwijziging.**

- Kolom 3 groepeert gelijke leesbare vindplaatsen uit andere regelingen bij een geopende paragraaf.
- Bij meerdere technische verwijzingen vanuit dezelfde vindplaats toont de toepassing één regel met het aantal verwijzingen.

## 1.01u-test — 2026-10-14

**Testwijziging.**

- Tabellen behouden voortaan alle alinea's uit de officiële bron in afzonderlijke regels binnen dezelfde cel.
- Opsommingen met `a.`, `b.` en vergelijkbare aanduidingen worden herkenbaar en uitgelijnd weergegeven.
## 1.01v-test — 2026-10-14

**Testwijziging.**

- Zoeken herkent een beheerde lijst van juridische woordvormen, zoals `opslag`, `opslaan` en `opgeslagen`.
- De zoekactie blijft een directe indexzoekopdracht; er is geen typefoutcontrole of algemene woordstamherkenning toegevoegd.
## 1.01w-test — 2026-10-14

**Testwijziging.**

- Behoud van officiële subscript- en superscriptmarkeringen in artikelen, bijlagen en tabellen.
- XML-witruimte wordt genormaliseerd zonder extra spaties vóór leestekens.

## 1.3f-test — 2026-11-01

**Kleine wijziging.**

- Voegt voor BAL hoofdstuk 4 een aparte pagina met gecontroleerde artikelsgewijze nota van toelichting toe.

## 1.3g-test — 2026-11-01

**Kleine wijziging.**

- Breidt de artikelsgewijze nota van toelichting in de testomgeving uit naar alle zes regelingen.

## 1.3h-test — 2026-11-02

**Kleine wijziging.**

- Verwijdert de algemene knop voor de memorie van toelichting uit de bovenbalk.

## 1.3i-test — 2026-11-02

**Kleine wijziging.**

- Voegt de Invoeringswet Omgevingswet (IWO) als zevende regeling toe, inclusief officiële bron, historie en verwijzingen.
- Maakt de artikelsgewijze toelichting overzichtelijker met gescheiden wettekst, logische alinea's en juridische inspringingen.

## 1.4j-test — 2026-11-05

**Kleine wijziging.**

- Herstelt de favorietenlijst bij grote browserzoom met begrensde breedte, afbreekbare namen en losse herstelcodeknoppen.

## 1.4k-test — 2026-11-05

**Kleine wijziging.**

- Voorkomt dat tijdelijk niet bereikbare online favorieten als een lege lijst worden getoond; probeert automatisch opnieuw en biedt een zichtbare herstelactie.
## 1.4l-test — afzonderlijke jurisprudentieproef

- Toont bij gecontroleerde BAL-artikelen een knop met het aantal beschikbare uitspraken.
- Opent de resultaten uitsluitend in een apart tabblad; de hoofdweergave van de Zoeker blijft ongewijzigd.
- Bevat alleen gecontroleerde ECLI-koppelingen met een link naar de officiële uitspraak op Rechtspraak.nl.
## 1.4m-test — samenvattingen bij jurisprudentie

- Toont per uitspraak een korte samenvatting met kern, oordeel en betekenis voor de regeling.
- Markeert een louter letterlijke wetsverwijzing expliciet, zonder daar een inhoudelijk oordeel aan te verbinden.
- Breidt de proefkoppeling voor rietopslag uit met de artikelen 3.184 en 3.185 BAL.

## 1.4n-test — jurisprudentieknop bij zoekresultaten

- Toont bij ieder artikelzoekresultaat een knop `Jurisprudentie (n)`, ook wanneer er nog geen uitspraak is opgenomen.
- Voegt een bedienbaar i-icoon toe met de beperkingen van de handmatig gecontroleerde proefset.

## 1.4s-test — 2026-11-07

**Kleine wijziging.**

- Maakt de jurisprudentieproef regeling-onafhankelijk voor alle zeven opgenomen regelingen.
- Gebruikt één gecontroleerde referentiestructuur zonder dubbele artikelindex en voegt een begrensde lokale kandidaatophaling toe.

## 1.4t-test — 2026-11-07

**Kleine wijziging.**

- Voegt op de jurisprudentiepagina een compacte testlijst toe met maximaal drie artikelen per regeling, zonder de volledige uitsprakenlijst te beperken.

## 1.4u-test — 2026-11-08

**Kleine wijziging.**

- Herstelt de start van de applicatie: regelingen laden weer nadat het wijzigingsvenster is geïnitialiseerd.
- Voegt een hervatbare, lokale kandidaatverwerking voor historische jurisprudentie toe; alleen gecontroleerde koppelingen worden zichtbaar.

## 1.4v-test — 2026-11-08

**Kleine wijziging.**

- Voegt een online GitHub-beoordelingsdossier voor jurisprudentiekandidaten toe, met afzonderlijke beoordelingstak en zonder automatische publicatie.
- Verfijnt de kandidaatverzameling: eerst omgevingsrecht, afzonderlijke voortgang en een optionele aanvullende zoekroute.

## 1.4w-test — 2026-11-08

**Kleine wijziging.**

- Beoordelt jurisprudentie voortaan per afzonderlijke uitspraak-artikelkoppeling, ook wanneer één uitspraak meerdere regelingen raakt.
- Voegt beoordelingsredenen en een transparant inzichtsrapport toe; zoekregels en zichtbare jurisprudentie veranderen nooit automatisch.

## 1.4x-test — 2026-11-09

**Kleine wijziging.**

**Voor gebruikers**

- Het venster 'Wat is er veranderd?' verschijnt alleen wanneer er voor u relevante wijzigingen zijn.

**Technisch beheer**

- Neemt release.json verplicht op in de publicatiebundel en controleert versie en releasenotities vóór publicatie.

## 1.4y-test — 2026-11-09

**Kleine wijziging.**

**Voor gebruikers**

- Het venster 'Wat is er veranderd?' toont voortaan alleen wijzigingen die voor gebruikers relevant zijn.

**Technisch beheer**

- Scheidt gebruikerswijzigingen van technische beheernotities en controleert dit automatisch tijdens de publicatie.

## 1.4z-test — 2026-11-09

**Kleine wijziging.**

**Voor gebruikers**

- Favorieten maken nu duidelijk of de herstelcode in deze browser wordt bewaard. Bij alleen tonen wordt uitgelegd dat de code na herladen opnieuw nodig is.

**Technisch beheer**

- Gerichte broncontrole toegevoegd voor bewaartoestand van de herstelcode.

## 1.4t-test — 2026-11-09

**Kleine wijziging.**

**Voor gebruikers**

- Jurisprudentie is in test uitgebreid naar alle opgenomen regelingen. Het wijzigingsvenster toont uitsluitend wijzigingen die voor gebruikers relevant zijn.

**Technisch beheer**

- Testlijn opnieuw genummerd vanaf productieversie 1.4s; 1.4t-test is de volgende kandidaat.

## 1.5-test — doorzoekbare nota van toelichting

- Toont de officiële nota van toelichting per regeling in een aparte, doorzoekbare pagina.
- Onderscheidt algemene en artikelsgewijze toelichting en maakt zoeken op artikelnummer mogelijk.
- Elke getoonde passage houdt een directe verwijzing naar de officiële vindplaats.

## 1.5a-test — 2026-11-09

**Kleine wijziging.**

**Voor gebruikers**

- De doorzoekbare nota van toelichting is beschikbaar per regeling, met algemene en artikelsgewijze toelichting.
- De Help legt uit hoe u de nota van toelichting gebruikt.

**Technisch beheer**

- De Pages-bundel bevat geen dubbele ruwe NVT-bronbestanden meer en controleert dit automatisch.
## 1.5b-test — 2026-11-10

**Kleine wijziging.**

**Voor gebruikers**

- De beoordeling van jurisprudentie uit 2024 kan voor alle opgenomen regelingen gecontroleerd worden voortgezet.
- Een overzicht laat per regeling zien hoeveel uitspraken en artikelkoppelingen nog beoordeling nodig hebben.

**Technisch beheer**

- De handmatige beoordelingsworkflow verwerkt maximaal 500 ECLI's per hervatbare batch.
- Onbeoordeelde kandidaten blijven buiten de openbare zoeker.
## 1.5d-test — 2026-11-10

**Technisch herstel.**

**Technisch beheer**

- Een tijdelijke blokkade bij een officiële NvT-bron stopt de testpublicatie niet meer wanneer een eerder succesvol opgehaalde officiële broncache beschikbaar is.
- De terugval wordt tijdens de build gecontroleerd en bevat geen productiegegevens.

## 1.5c-test — 2026-11-10

**Kleine wijziging.**

**Voor gebruikers**

- Bijlagen tonen nu een knop naar de officiële nota van toelichting wanneer daarvoor betrouwbare toelichting beschikbaar is.
- Toelichting via het artikel dat een bijlage aanwijst wordt duidelijk als zodanig getoond.

**Technisch beheer**

- De bijlagekoppelingen worden voor alle regelingen brongebonden opgebouwd en gecontroleerd.
## 1.5e-test — 2026-11-12

**Kleine wijziging.**

**Voor gebruikers**

- De proef met jurisprudentie is uit de testomgeving verwijderd.

## 1.5f-test — nauwkeurigere BAL-bodemtoelichting

- Voegt de officiële wijzigingsnota Staatsblad 2021, 98 toe aan de toelichting bij de actuele BAL-bodemregels.
- Koppelt toelichting per artikel; tekst van een volgend artikel wordt niet meer bij het vorige artikel getoond.

## 1.5g-test — duidelijke gedeelde NvT-toelichting

- Vervangt wederzijdse lijsten met artikelnummers door één duidelijke aanduiding van het bereik van gedeelde paragraaftoelichting.

## 1.5h-test — gecontroleerde wijzigingsbronnen voor de NvT

- Nieuwe officiële wijzigingsnota's worden alleen toegelaten na bron-, regeling-, artikelkoppelings- en regressiecontrole.
- Inventariseert officiële wijzigingsbronnen voor alle zeven regelingen zonder ongecontroleerde bronnen aan gebruikers te tonen.

## 1.5i-test — opschoning verwijderde jurisprudentieproef

- Verwijdert een resterende, niet-zichtbare klikafhandeling van de beëindigde jurisprudentieproef.
- De testcontrole blokkeert voortaan terugkeer van de pagina, het script, de gegevens of appcode voor jurisprudentie.

## 1.5j-test — volledige context bij terugverwijzingen

- Een terugverwijzing vanuit een andere regeling opent het volledige bronartikel in kolom 2.
- De verwijzende passage wordt gemarkeerd en de relatie met het oorspronkelijke artikel is zichtbaar.

## 1.5k-test — leesbare bijlageteksten

- Teksten en opsommingen in bijlagen volgen nu beter de juridische inspringing en leesvolgorde.
- De testbouw controleert de juridische tekstformattering automatisch na het opbouwen van de officiële gegevens.

## 1.5l-test — herstel opmaakcontrole

- Herstelt de testpublicatie door officiële regeleinden en afbrekingen in bronmateriaal correct te behandelen.

## 1.5m-test — testbare stabiliteitslaag

- Scheidt de regels voor favorieten, zoekgeschiedenis en terugverwijzingen van de hoofdapplicatie.
- Controleert deze kritieke gebruikersstromen automatisch vóór publicatie.
- Breidt de promotiecontrole uit met de gedeelde gedragslaag en toont duidelijke bouwfasen in de workflowlog.

## 1.5n-test — browserproeven en lintcontrole

- Verdeelt navigatie-, laad- en viewerweergavelogica verder over afzonderlijke modules.
- Voegt browserproeven toe voor zoeken, favorieten, terugverwijzingen en de artikelsgewijze toelichting.
- Voert een lintcontrole uit vóór de juridische build.

## 1.5o-test — herstel browserproef en administratieve opschoning

- Herstelt de browserproef voor artikelen met meerdere zichtbare favorietenknoppen.
- Verwijdert actuele jurisprudentieverwijzingen uit controles en lokale uitsluitregels; historische releasenotities blijven behouden.

## 1.5p-test — gerichte browserproef

- Herstelt de browserproef zodat uitsluitend een artikel met een externe terugverwijzing wordt geopend.

## 1.5q-test — robuuste browserproef

- Herstelt de browserproef zodat het gekozen artikelnummer robuust wordt gevonden.

## 1.6-test — context en actuele hulp

- Terugverwijzingen openen met het volledige actuele bronartikel, zodat de juridische context zichtbaar blijft.
- Werkt Help en vragen en antwoorden bij voor terugverwijzingen, online favorieten en de nota van toelichting.

## 1.6a-test — herstel browser-smoketest

- Werkt de browserproef bij naar Playwright 1.65.1, geschikt voor de huidige GitHub-runner.

## 1.6b-test — betrouwbare browserproef

- Maakt de browserproef reproduceerbaar met vaste afhankelijkheden, schone browsercontexten en opgeslagen foutdiagnose.
- Voorkomt overlappende browserproeven en werkt de GitHub Actions-runtime bij.

## 1.6c-test — eenduidige artikelproef

- Herstelt de browserproef voor gelijkgenummerde afdelingen en artikelen door het juridische type expliciet mee te testen.
- Blokkeert de gegevensimport bij dubbele juridische sleutels of dubbelzinnige tabelverwijzingen.

## 1.6d-test — 2026-11-19

**Kleine wijziging.**

**Technisch beheer**

- Maakt de centrale omgevingsconfiguratie leidend voor browseropslag, wijzigingsmeldingen, startcontrole en beheer-MFA, zodat dezelfde geteste programmatuur veilig naar productie kan worden gepromoveerd.

## 1.6e-test — 2026-11-19

**Kleine wijziging.**

**Voor gebruikers**

- Artikelverwijzingen uit bijlagekoppen worden nu als terugverwijzing getoond.
- Een bijlage uit dezelfde regeling opent vanuit een terugverwijzing volledig in kolom 3.

**Technisch beheer**

- Voegt een omgevingsmanifest en workflowcontractcontrole toe, zodat ongeldige test- of productieafhankelijkheden de bouw vooraf blokkeren.

## 1.6i-test — 2026-11-19

**Kleine wijziging.**

**Technisch beheer**

- Herstelt de registratie van releases met gescheiden gebruikers- en technische notities.

## 1.6j-test — 2026-11-23

**Kleine wijziging.**

**Voor gebruikers**

- De zoekbalk is compacter op brede schermen, zonder beperkingen voor lange zoekopdrachten.
- Zoeken herkent veelvoorkomende woordvormen en laat tijdens het typen zien welke vormen aanvullend worden meegenomen.

## 1.6k-test — 2026-11-23

**Kleine wijziging.**

**Voor gebruikers**

- Zoekresultaten worden standaard gegroepeerd weergegeven binnen hoofdstuk, afdeling of paragraaf.
- U kunt desgewenst wisselen naar alleen artikelen of naar alle resultaten.

## 1.6l-test — 2026-11-23

**Kleine wijziging.**

**Voor gebruikers**

- Nota's van toelichting verwijzen voortaan rechtstreeks naar de gebruikte officiële vindplaats, wanneer die betrouwbaar is vastgesteld.
- Toelichting van een volgend onderdeel wordt niet langer onder het voorafgaande artikel getoond.

**Technisch beheer**

- Voegt regressiecontrole toe voor officiële NvT-ankers en grenzen tussen toelichtingsblokken.

## 1.6m-test — 2026-11-23

**Kleine wijziging.**

**Technisch beheer**

- Herstelt de publicatiecontrole voor officiële NvT-vindplaatsen met een exact bronanker.

## 1.6n-test — 2026-11-23

**Kleine wijziging.**

**Voor gebruikers**

- Bijlagen tonen alleen een nota van toelichting wanneer die aantoonbaar uit een officiële bron komt.

**Technisch beheer**

- Blokkeert directe en afgeleide schijntoelichtingen bij bijlagen zonder officiële NvT-inhoudsopgave.

## 1.7-test — 2026-11-23

**Functionele verbetering.**

**Voor gebruikers**

- De toelichting bij artikelen blijft leesbaar wanneer de officiële bron een zin over meerdere regels afbreekt.
- Juridische koppen in de nota van toelichting volgen voortaan de structuur van de officiële bron.

**Technisch beheer**

- Voegt brongebonden kopstructuur en regressieproeven toe voor NvT-weergave.

## 1.7a-test — 2026-12-04

- Herstel van de preproductie-browsertest: na een regelingswissel wordt de zoekactie via Enter uitgevoerd, zodat de test niet meer afhankelijk is van een asynchroon bijgewerkte knopstatus.
- Dit is uitsluitend een technische herstelrelease; er is geen gebruikersmelding bij het starten van de applicatie.

## 1.7b-test — 2026-12-04

**Technisch herstel.**

**Technisch beheer**

- Herstelreleases worden veilig als klein technisch type geregistreerd, zodat de releaseadministratie een publicatie of smoketest niet kan blokkeren.

## 1.7c-test — 2026-12-04

**Technisch herstel.**

**Technisch beheer**

- Voegt de gecontroleerde bronlaag voor regelingbrede publicatiehistorie toe aan de dagelijkse testbouw.

## 1.8-test — 2026-12-04

**Functionele verbetering.**

**Voor gebruikers**

- De toepassing meldt eenmalig wanneer officiële nieuwe regels zijn toegevoegd.
- Via Wijzigingshistorie naast Regels op de kaart is de volledige officiële publicatiehistorie per regeling beschikbaar.

**Technisch beheer**

- Bouwt en vergelijkt dagelijks de officiële regelingbrede publicatiehistorie vanaf 1 januari 2024.

## 1.15-test — 2026-12-10

**Grote wijziging.**

**Voor gebruikers**

- De artikelhistorie toont nu per artikel het volledige officiële wijzigingenoverzicht, met de bron en datum van inwerkingtreding.

**Technisch beheer**

- De bronlaag bewaart per actief artikel de exacte officiële wijzigingstabel van wetten.nl lokaal. Bij een gewijzigde regelingpublicatie wordt alleen de bronlaag van die regeling opnieuw gecontroleerd.

## 1.15a-test — 2026-12-10

**Kleine wijziging.**

**Technisch beheer**

- Officiële artikelbronnen worden bronvriendelijk opgebouwd: maximaal twee verzoekstarts per seconde, herproeven bij tijdelijke 403/rate-limit en een contracttest die de lokale Windows-hulp afhankelijkheid uitsluit.

## 1.16-test — 2026-12-10

**Grote wijziging.**

**Voor gebruikers**

- Het wijzigingenoverzicht bij een artikel toont nu uitsluitend unieke juridische bron- en inwerkingtredingsmomenten.

## 1.16a-test — 2026-12-10

**Kleine wijziging.**

**Technisch beheer**

- Wijzigingsmeldingen gebruiken nu uitsluitend de via de omgevingsconfiguratie toegewezen browseropslag; test en productie kunnen deze status niet meer delen.

## 1.16b-test — 2026-12-24

**Kleine wijziging.**

**Technisch beheer**

- Hervat gecontroleerde artikelbronopbouw na onderbreking en registreert bronmetingen.

## 1.16c-test — 2026-12-24

**Kleine wijziging.**

**Technisch beheer**

- Herstart de testbouw begrensd bij tijdelijke uitval van officiële artikelbronnen.

## 1.16d-test — 2026-12-24

**Kleine wijziging.**

**Technisch beheer**

- Hervat broncontrole ook na een publicatie met gecontroleerde terugvalcache.

## 1.16e-test — 2026-12-24

**Kleine wijziging.**

**Technisch beheer**

- Herstart ook bij tijdelijke uitval van de officiële regelingzoekdienst.

## 1.16f-test — 2026-12-24

**Kleine wijziging.**

**Technisch beheer**

- Controleert behoud van het vorige herstelpunt bij herpublicatie van dezelfde versie.

## 1.16g-test — 2026-12-30

**Kleine wijziging.**

**Technisch beheer**

- Herstart bij tijdelijke verbindingsfouten in artikelhistorie en slaat smoketest over wanneer geen testpublicatie plaatsvond.

## 1.16h-test — 2026-12-30

**Kleine wijziging.**

**Technisch beheer**

- Herkent aangekondigde sterartikelen met een eigen officiële bron naast geldende gelijkgenummerde artikelen.

## 1.16i-test — 2026-12-30

**Kleine wijziging.**

**Technisch beheer**

- Behoudt officiële onderdelen met numerieke suffixen in artikelhistorieroutes en herstelt oude routes gecontroleerd.
