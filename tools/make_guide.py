"""
Crea Guida_RouteRewind.pdf (guida all'uso) con lo stesso impianto grafico delle
guide di APPhash. Le figure si trovano in docs/figure/.
Uso: python tools/make_guide.py
"""
import os
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, Image, KeepTogether, ListFlowable,
                                ListItem, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app_info import APP_VERSION  # noqa: E402

FIG = os.path.join(ROOT, "docs", "figure")
ICON = os.path.join(ROOT, "assets", "icon.png")
OUT = os.path.join(ROOT, "Guida_RouteRewind.pdf")

FONT_DIRS = ["/usr/share/fonts/truetype/liberation", "C:/Windows/Fonts"]


def _reg(name, files):
    for d in FONT_DIRS:
        for f in files:
            p = os.path.join(d, f)
            if os.path.exists(p):
                pdfmetrics.registerFont(TTFont(name, p))
                return
    raise SystemExit(f"Font non trovato: {files}")


_reg("Sans", ["LiberationSans-Regular.ttf", "arial.ttf"])
_reg("Sans-Bold", ["LiberationSans-Bold.ttf", "arialbd.ttf"])
_reg("Sans-Italic", ["LiberationSans-Italic.ttf", "ariali.ttf"])
_reg("Mono", ["LiberationMono-Regular.ttf", "cour.ttf"])
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Italic", boldItalic="Sans-Bold")

NAVY = colors.HexColor("#12233f")
INK = colors.HexColor("#1f2937")
MUTED = colors.HexColor("#6b7280")
LINE = colors.HexColor("#e2e8f0")
BLUE = colors.HexColor("#2563eb")
BOXBG = colors.HexColor("#eef4ff")
HEADBG = colors.HexColor("#f1f5f9")

st = {
    "body": ParagraphStyle("body", fontName="Sans", fontSize=10, leading=14.5, textColor=INK, spaceAfter=6),
    "h1": ParagraphStyle("h1", fontName="Sans-Bold", fontSize=15, leading=19, textColor=NAVY,
                         spaceBefore=14, spaceAfter=6, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="Sans-Bold", fontSize=11, leading=15, textColor=NAVY,
                         spaceBefore=8, spaceAfter=3, keepWithNext=1),
    "cap": ParagraphStyle("cap", fontName="Sans-Italic", fontSize=8.5, leading=11, textColor=MUTED,
                          alignment=TA_CENTER, spaceBefore=3, spaceAfter=10),
    "cell": ParagraphStyle("cell", fontName="Sans", fontSize=9, leading=12, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Sans-Bold", fontSize=9, leading=12, textColor=INK),
    "box": ParagraphStyle("box", fontName="Sans", fontSize=9.5, leading=13.5, textColor=INK),
    "faq": ParagraphStyle("faq", fontName="Sans-Bold", fontSize=10, leading=14, textColor=NAVY,
                          spaceBefore=7, spaceAfter=2, keepWithNext=1),
}

W = A4[0] - 40 * mm
fig_n = [0]


def P(t, s="body"):
    return Paragraph(t, st[s])


def code(t):
    return f'<font name="Mono" size="9">{t}</font>'


def bullets(items):
    return ListFlowable([ListItem(P(i), leftIndent=12) for i in items], bulletType="bullet",
                        start="•", leftIndent=12, bulletFontSize=8, spaceAfter=6)


def steps(items, start=1):
    return ListFlowable([ListItem(P(i), leftIndent=14) for i in items], bulletType="1", start=start,
                        leftIndent=14, bulletFontName="Sans", bulletFontSize=10, spaceAfter=6)


def box(t):
    tb = Table([[P(t, "box")]], colWidths=[W])
    tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BOXBG), ("LINEBEFORE", (0, 0), (0, -1), 2.5, BLUE),
                            ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                            ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return KeepTogether([tb, Spacer(1, 8)])


def table(head, rows, widths, title=None):
    data = [[P(h, "cellb") for h in head]] + [[P(c, "cell") for c in r] for r in rows]
    tb = Table(data, colWidths=[W * w for w in widths], repeatRows=1)
    tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), HEADBG), ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    pre = [P(title, "h2")] if title else []
    return KeepTogether(pre + [tb, Spacer(1, 8)])


def figure(name, caption, width=W):
    from PIL import Image as PILImage
    p = os.path.join(FIG, name + ".png")
    iw, ih = PILImage.open(p).size
    width = min(width, W - 16)
    h = width * ih / iw
    if h > 120 * mm:
        h = 120 * mm
        width = h * iw / ih
    fig_n[0] += 1
    img = Image(p, width=width, height=h)
    frame = Table([[img]], colWidths=[width + 16])
    frame.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#e5e7eb")),
                               ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("TOPPADDING", (0, 0), (-1, -1), 8),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    return KeepTogether([frame, P(f"Figura {fig_n[0]}. {caption}", "cap")])


# --------------------------------------------------------------------------- pagine
def cover(c, doc):
    w, h = A4
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, 0, w, h, fill=1, stroke=0)
    c.drawImage(ICON, w / 2 - 28 * mm, h * 0.60, 56 * mm, 56 * mm, mask="auto")
    c.setFillColor(colors.white)
    c.setFont("Sans-Bold", 38)
    c.drawCentredString(w / 2, h * 0.51, "RouteRewind")
    c.setFont("Sans", 14)
    c.setFillColor(colors.HexColor("#cbd5e1"))
    c.drawCentredString(w / 2, h * 0.47, "Guida all'uso")
    c.setStrokeColor(colors.HexColor("#475569"))
    c.line(w / 2 - 30 * mm, h * 0.445, w / 2 + 30 * mm, h * 0.445)
    c.setFont("Sans", 10.5)
    c.drawCentredString(w / 2, h * 0.41, "Ricostruzione e animazione su mappa di percorsi")
    c.drawCentredString(w / 2, h * 0.39, "da file con coordinate, data e ora")
    c.setFont("Sans", 9)
    c.setFillColor(colors.HexColor("#94a3b8"))
    c.drawString(20 * mm, 18 * mm, "Ciccarese Giovanni")
    c.drawRightString(w - 20 * mm, 18 * mm, f"Versione {APP_VERSION}")
    c.restoreState()


def page(c, doc):
    w, h = A4
    c.saveState()
    c.drawImage(ICON, 20 * mm, h - 17 * mm, 6 * mm, 6 * mm, mask="auto")
    c.setFont("Sans-Bold", 10)
    c.setFillColor(NAVY)
    c.drawString(28 * mm, h - 15.3 * mm, "RouteRewind")
    c.setFont("Sans", 9)
    c.setFillColor(MUTED)
    c.drawRightString(w - 20 * mm, h - 15.3 * mm, "Guida all'uso")
    c.setStrokeColor(LINE)
    c.line(20 * mm, h - 20 * mm, w - 20 * mm, h - 20 * mm)
    c.drawCentredString(w / 2, 12 * mm, f"Pagina {doc.page - 1}")
    c.restoreState()


class Nothing(Flowable):
    def wrap(self, *a):
        return 0, 0

    def draw(self):
        pass


def build():
    doc = BaseDocTemplate(OUT, pagesize=A4, title="RouteRewind - Guida all'uso", author="Ciccarese Giovanni",
                          leftMargin=20 * mm, rightMargin=20 * mm, topMargin=26 * mm, bottomMargin=20 * mm)
    fr = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
    doc.addPageTemplates([PageTemplate("cover", [fr], onPage=cover), PageTemplate("page", [fr], onPage=page)])
    s = [Nothing(), NextPageTemplate("page"), PageBreak()]

    # 1 ------------------------------------------------------------------------
    s += [P("1. A cosa serve RouteRewind", "h1"),
          P("RouteRewind legge un file che contiene una serie di posizioni con data e ora, disegna sulla mappa il "
            "<b>percorso</b> e lo fa rivedere in movimento, come un video, con un segnaposto che si sposta da un "
            "punto all'altro nell'ordine cronologico."),
          P("Serve, ad esempio, a ricostruire gli spostamenti registrati in un tabulato, in un'esportazione GPS o in "
            "una cronologia delle posizioni, e a produrre un report con mappa, distanze, tempi e velocità."),
          bullets(["si apre il file con i pulsanti oppure trascinandolo nella finestra;",
                   "legge PDF, Excel, CSV, Word, GPX, KML/KMZ, GeoJSON, JSON, NMEA, TXT e HTML, cercando da solo "
                   "le coordinate e la data e ora;",
                   "anima il percorso con velocità regolabile e permette di partire da qualsiasi momento della "
                   "cronologia;",
                   "mostra un solo giorno o una fascia oraria (mattina, pomeriggio, sera, notte) con un clic;",
                   "colora di rosso le soste più lunghe di 5 minuti e le elenca con orario e durata;",
                   "salva l'analisi in un file che si riapre senza dover rileggere il file di partenza;",
                   "mostra la mappa stradale o satellitare e, con le mappe offline, funziona anche senza Internet;",
                   "salva il report in formato HTML o PDF."]),
          box("<b>Il programma non modifica mai i file aperti</b>: li legge soltanto. I dati restano sul computer; "
              "dalla rete vengono scaricate solo le immagini della mappa.")]

    # 2 ------------------------------------------------------------------------
    s += [P("2. Avvio del programma", "h1"),
          P("RouteRewind è disponibile in due versioni con le stesse funzioni: quella del Microsoft Store, che si "
            "installa e si aggiorna da sola, e quella portatile, che non richiede installazione."),
          P("Versione Microsoft Store", "h2"),
          P("<b>Installazione.</b> Aprire l'app Microsoft Store dal menu Start, cercare <b>RouteRewind</b> e premere "
            "<b>Scarica</b> (o <b>Installa</b>). In alternativa si può aprire dal browser l'indirizzo "
            f"{code('apps.microsoft.com/detail/9p41jc57spds')} e proseguire da lì. L'app è gratuita."),
          P("<b>Avvio.</b> Al termine dell'installazione RouteRewind compare nel menu Start; per averla sempre a "
            "portata di mano si può aggiungere a Start o alla barra delle applicazioni con il tasto destro del mouse."),
          P("<b>Aggiornamenti.</b> Le nuove versioni vengono installate automaticamente dal Microsoft Store. Per "
            "controllare subito: Microsoft Store › Raccolta › Ottieni aggiornamenti."),
          P("<b>Disinstallazione.</b> Impostazioni › App › App installate, cercare RouteRewind, premere i tre puntini "
            "accanto al nome e scegliere Disinstalla. I report salvati non vengono cancellati."),
          P("Versione portatile", "h2"),
          P("Si scarica da GitHub, pagina <b>Releases</b> di " + code("github.com/gcblack1984/RouteRewind") +
            ", come file zip ({}). Dopo averlo estratto il programma è pronto all'uso. La cartella contiene il "
            "programma e i componenti di cui ha bisogno, che devono restare affiancati.".format(
                code("RouteRewind-v…-windows-x64.zip"))),
          figure("folder", "Contenuto della cartella della versione portatile", W * 0.62),
          bullets(["<b>RouteRewind.exe</b> è il programma: fare doppio clic per avviarlo;",
                   "<b>_internal</b> contiene i componenti necessari al funzionamento e non va spostata, rinominata "
                   "né cancellata;",
                   "<b>Guida_RouteRewind.pdf</b> è questa guida, richiamabile anche dal pulsante <b>Guida</b> del "
                   "programma o con il tasto F1."]),
          box("La cartella può essere copiata dove si preferisce, anche su chiavetta USB, purché venga spostata "
              "<b>intera</b>. Per comodità si può creare sul desktop un collegamento a RouteRewind.exe."),
          P("La versione portatile non modifica Windows: per rimuoverla basta eliminare la cartella. Non essendo "
            "firmata digitalmente, al primo avvio Windows può mostrare un avviso; in quel caso premere <b>Ulteriori "
            "informazioni</b> e poi <b>Esegui comunque</b>. Con la versione del Microsoft Store l'avviso non compare."),
          P("La schermata di avvio", "h2"),
          P("All'avvio compare subito, al centro dello schermo, la schermata di caricamento con la barra di "
            "avanzamento, che indica cosa si sta preparando. Dopo almeno tre secondi si apre la finestra principale."),
          figure("splash", "Schermata di avvio con barra di caricamento", W * 0.62)]

    # 3 ------------------------------------------------------------------------
    s += [P("3. La finestra principale", "h1"),
          P("La finestra è divisa in tre zone: la mappa al centro, sotto la mappa la scelta del periodo e i comandi "
            "di riproduzione, a destra l'elenco dei punti e delle soste."),
          figure("main_areas", "La finestra principale con un percorso caricato e le sue aree"),
          table(["N.", "Area", "A cosa serve"], [
              ["1", "Menu e barra degli strumenti", "Apri, Salva analisi, Report HTML, Report PDF, Mappe offline, "
               "Cronologia dei punti (mostra o nasconde l'elenco a destra), Guida, Informazioni. Nei menu ci sono "
               "anche Impostazioni, i comandi delle mappe offline e quelli per cambiare giorno."],
              ["2", "Mappa", "Percorso tratteggiato grigio, parte già percorsa in blu, segnaposto rosso, partenza "
               "verde e arrivo blu scuro. Le soste sono in rosso, con il numero. Rotellina del mouse per lo zoom, "
               "trascinamento per spostarsi; il pulsante in alto a destra cambia il tipo di mappa."],
              ["3", "Periodo", "Giorno da visualizzare, pulsanti delle fasce orarie e orario personalizzato "
               "(capitolo 6)."],
              ["4", "Riproduzione e cursore", "Torna all'inizio, Avvia/Pausa, Ferma, Vai alla fine. Il cursore "
               "sceglie il momento da cui partire; ai lati ci sono data e ora del primo e dell'ultimo punto."],
              ["5", "Modalità e velocità", "Come scorre l'animazione e quanto velocemente (capitolo 8)."],
              ["6", "Segui il segnaposto / Vedi tutto", "Mantiene il segnaposto nell'inquadratura durante "
               "l'animazione; Vedi tutto riporta la mappa sull'intero percorso."],
              ["7", "Riga informazioni", "Punto corrente, data e ora, coordinate e distanza percorsa fino a quel "
               "momento sul totale."],
              ["8", "Punti e Soste", "Scheda Punti: numero, data e ora, coordinate e velocità dal punto precedente; "
               "le righe delle soste sono rosa. Scheda Soste: elenco delle soste (capitolo 7). Un clic su una riga "
               "porta il segnaposto lì."],
              ["9", "Barra di stato", "Nome del file, numero di punti, distanza, durata, numero di soste e metodo di "
               "lettura usato."],
          ], [0.06, 0.27, 0.67])]

    # 4 ------------------------------------------------------------------------
    s += [KeepTogether([P("4. Aprire un file", "h1"),
          steps(["Premere <b>Apri</b> (o Ctrl+O) e scegliere il file, oppure trascinarlo nella finestra. Allo "
                 "stesso modo si riapre un'analisi salvata (file .rrw, capitolo 12).",
                 "Attendere la lettura: con PDF di molte pagine compare l'avanzamento pagina per pagina.",
                 "Il percorso viene disegnato e la mappa si adatta per mostrarlo tutto. Nella barra di stato si "
                 "leggono numero di punti, distanza, durata e il modo in cui il file è stato letto.",
                 "Se durante la lettura sono stati scartati punti (ad esempio senza data o duplicati) compare un "
                 "messaggio che lo spiega."])]),
          P("Aprire con il trascinamento", "h2"),
          P("Da Esplora file trascinare il file e rilasciarlo in un punto qualsiasi della finestra. Durante il "
            "trascinamento la mappa si colora di azzurro con la scritta <b>Rilascia il file per caricare il "
            "percorso</b>. Se si trascinano più file insieme viene aperto solo il primo."),
          figure("drop", "Trascinamento di un file sulla finestra di RouteRewind"),
          table(["Formato", "Cosa viene letto"], [
              ["PDF", "Tabelle e testo delle pagine. Serve testo selezionabile: un PDF ottenuto da scansione va "
               "prima passato all'OCR."],
              ["Excel (XLSX, XLSM, XLS)", "Tutti i fogli, con le date nel formato di Excel."],
              ["CSV, TSV, TXT, LOG", "Separatori virgola, punto e virgola, tabulazione o barra verticale; "
               "codifiche UTF-8, UTF-16 e Windows."],
              ["Word (DOCX)", "Tabelle e paragrafi del documento."],
              ["GPX", "Punti di tracce, percorsi e waypoint con il loro orario."],
              ["KML, KMZ", "Segnaposti con data e tracce temporizzate (Google Earth)."],
              ["GeoJSON, JSON", "Punti e linee con le proprietà di data e ora; anche la cronologia delle "
               "posizioni di Google Takeout (Records.json)."],
              ["NMEA", "Frasi $GPRMC dei registratori GPS."],
              ["HTML", "Pagine web salvate, lette come testo."],
          ], [0.28, 0.72], "Formati supportati")]

    # 5 ------------------------------------------------------------------------
    s += [P("5. Come vengono riconosciute coordinate e date", "h1"),
          P("RouteRewind cerca prima una tabella con intestazioni riconoscibili. Se non la trova, legge il file riga "
            "per riga e cerca in ogni riga una coppia di coordinate e una data con ora. Fra i due metodi viene "
            "tenuto quello che trova più punti datati."),
          table(["Cosa", "Esempi riconosciuti"], [
              ["Intestazioni delle colonne", "Lat, Latitudine, Latitude; Lon, Lng, Long, Longitudine; Coordinate, "
               "Posizione, GPS; Data, Ora, Data/Ora, Timestamp"],
              ["Coordinate decimali", f"{code('40.783500, 17.236500')} oppure con la virgola decimale "
               f"{code('40,7835  17,2365')}"],
              ["Gradi, primi, secondi", code("40°47'0.6\"N 17°14'11.4\"E") + " (anche O per ovest)"],
              ["Testo e link", f"{code('Lat: 40,7835 Lon: 17,2365')}; link di Google Maps con "
               f"{code('?q=40.7835,17.2365')}"],
              ["Data e ora", f"{code('14/11/2026 08:30')}, {code('14-11-2026 ore 08:30:15')}, "
               f"{code('2026-11-14T08:30:00Z')}, {code('14 nov 2026 08:30')}; data e ora anche in colonne "
               "separate; numeri Unix e date di Excel"],
          ], [0.28, 0.72]),
          bullets(["i punti vengono ordinati per data e ora, anche se nel file sono in disordine;",
                   "gli orari indicati in UTC (con Z o +00:00, come in GPX, KML e NMEA) sono convertiti "
                   "nell'ora locale del computer;",
                   "le date ambigue sono lette come giorno/mese/anno; il formato mese/giorno viene riconosciuto "
                   "solo quando il primo numero supera 12;",
                   "se almeno metà dei punti ha data e ora, quelli senza vengono scartati; altrimenti si mantiene "
                   "l'ordine del file e l'animazione procede a velocità uniforme;",
                   "i punti ripetuti (stesse coordinate e stessa ora) vengono contati una sola volta."])]

    # 6 ------------------------------------------------------------------------
    # 6 ------------------------------------------------------------------------
    s += [P("6. Scegliere il periodo da visualizzare", "h1"),
          P("Quando il file copre più giorni, la mappa può mostrare un giorno alla volta: compaiono solo la linea e "
            "i punti di quel giorno, e animazione, elenco, soste e report si riferiscono soltanto a quelli. La barra "
            "<b>Periodo</b> si trova subito sotto la mappa."),
          steps(["Scegliere il giorno dall'elenco <b>Periodo</b>. La prima voce, <b>Tutti i giorni</b>, mostra "
                 "l'intero file.",
                 "Per restringere a una parte della giornata premere uno dei pulsanti delle fasce orarie.",
                 "Per un orario diverso scrivere l'ora di inizio in <b>dalle</b> e quella di fine in <b>alle</b>, poi "
                 "premere Invio. Con <b>alle</b> a 00:00 il periodo arriva fino a mezzanotte.",
                 "A destra si legge il periodo scelto e quanti punti contiene, sul totale del file."]),
          figure("period", "Secondo giorno del file di esempio, fascia del mattino: restano visibili solo la linea "
                 "e le soste di quella mattina"),
          table(["Pulsante", "Orario", "Tasto rapido"], [
              ["Intera giornata", "00:00 – 24:00", "Alt+G"], ["Notte", "00:00 – 06:00", "Alt+N"],
              ["Mattina", "06:00 – 12:00", "Alt+M"], ["Pomeriggio", "12:00 – 18:00", "Alt+P"],
              ["Sera", "18:00 – 24:00", "Alt+S"], ["Tutti i giorni", "intero file", "Alt+T"],
              ["Giorno precedente / successivo", "stessa fascia oraria", "PagSu / PagGiù"],
          ], [0.4, 0.3, 0.3]),
          P("Cambiando giorno la fascia oraria scelta resta la stessa: con <b>Sera</b> attiva, PagGiù mostra la sera "
            "del giorno dopo. Se nel periodo scelto non ci sono punti il programma lo segnala e lascia la "
            "visualizzazione com'era. I pulsanti sono disattivati quando il file non ha date e ore.")]

    # 7 ------------------------------------------------------------------------
    s += [P("7. Le soste", "h1"),
          P("RouteRewind riconosce da solo le soste: una serie di punti consecutivi che restano entro 100 metri dal "
            "punto di arrivo per almeno 5 minuti. Sulla mappa ogni sosta ha un segnaposto rosso numerato e i suoi "
            "punti sono rossi; passando con il mouse sul segnaposto compaiono durata, arrivo e partenza. Nella "
            "scheda <b>Punti</b> le righe delle soste sono rosa."),
          P("La scheda <b>Soste</b>, accanto a Punti, le elenca con arrivo, partenza, durata e posizione. Un clic su "
            "una sosta, nell'elenco o sulla mappa, porta il segnaposto al momento dell'arrivo."),
          figure("stops_tab", "Elenco delle soste del periodo visualizzato", W * 0.7),
          P("Durata minima e distanza si cambiano da <b>Impostazioni › Soste…</b>: ad esempio 15 minuti per vedere "
            "solo le fermate lunghe, oppure 300 metri per dati poco precisi come quelli delle celle telefoniche. Le "
            "impostazioni valgono anche per il report."),
          box("La durata è misurata fra il primo e l'ultimo punto registrati nello stesso luogo. Se il dispositivo "
              "registra una posizione ogni 10 minuti, una sosta di 45 minuti può risultare di 40. Un unico punto "
              "seguito da un lungo intervallo non è considerato sosta, perché non si sa quando il dispositivo è "
              "ripartito.")]

    s += [KeepTogether([P("8. Riprodurre il percorso", "h1"),
          steps(["Scegliere la <b>Modalità</b> e regolare la <b>Velocità</b> con il cursore accanto.",
                 "Per partire da un momento preciso trascinare il cursore della cronologia, fare clic su un punto "
                 "della mappa oppure su una riga dell'elenco a destra.",
                 "Premere <b>Avvia</b> (o la barra spaziatrice). Il segnaposto percorre la traccia lasciando in blu "
                 "la parte già fatta; l'elenco evidenzia il punto raggiunto.",
                 "<b>Pausa</b> ferma l'animazione dove si trova; <b>Ferma</b> la interrompe e torna all'inizio."])]),
          figure("animation", "Animazione in tempo reale accelerato: il segnaposto è fra Alberobello e Locorotondo"),
          table(["Modalità", "Come funziona", "Velocità disponibili"], [
              ["Velocità uniforme", "Ogni passaggio da un punto al successivo dura lo stesso tempo, qualunque sia "
               "l'intervallo reale. Utile per seguire la sequenza dei luoghi.", "da 0,25 a 200 punti al secondo"],
              ["Tempo reale accelerato", "Rispetta gli intervalli reali fra i punti: le soste durano di più, i "
               "tratti veloci scorrono rapidi. La riga informazioni mostra l'ora simulata.",
               "da ×1 a ×86.400 (un giorno al secondo)"],
          ], [0.22, 0.5, 0.28]),
          P("La modalità in tempo reale è disponibile solo quando tutti i punti hanno data e ora. Con <b>Segui il "
            "segnaposto</b> attivo la mappa si sposta da sola quando il segnaposto si avvicina al bordo; "
            "disattivandolo si può tenere ferma un'inquadratura scelta a mano."),
          table(["Tasto", "Azione"], [
              ["Barra spaziatrice", "Avvia / Pausa"], ["Freccia destra / sinistra", "Punto successivo / precedente"],
              ["Home", "Torna all'inizio"], ["Ctrl+O", "Apri un file o un'analisi"], ["Ctrl+S", "Salva analisi"],
              ["Alt+G, N, M, P, S", "Intera giornata, notte, mattina, pomeriggio, sera"],
              ["Alt+T", "Tutti i giorni"], ["PagSu / PagGiù", "Giorno precedente / successivo"],
              ["Ctrl+R / Ctrl+P", "Report HTML / Report PDF"],
              ["F1", "Apre questa guida"], ["Ctrl+Q", "Esci"],
          ], [0.35, 0.65], "Tasti rapidi")]

    # 7 ------------------------------------------------------------------------
    s += [P("9. Le mappe", "h1"),
          P("Il pulsante con i livelli, in alto a destra sulla mappa, permette di scegliere lo sfondo. Le mappe "
            "online richiedono la connessione a Internet."),
          figure("layers", "Scelta del tipo di mappa", W * 0.8),
          table(["Mappa", "Caratteristiche"], [
              ["Stradale (online)", "Strade, località e confini (CARTO, dati OpenStreetMap). È quella proposta "
               "all'apertura."],
              ["Chiara (online)", "Come la stradale ma con colori tenui, che fanno risaltare il percorso."],
              ["Satellite (online)", "Immagini satellitari (Esri)."],
              ["Offline · nome", "Mappe salvate sul computer, utilizzabili senza Internet (capitolo 10)."],
          ], [0.28, 0.72]),
          box("Le mappe stradale e chiara usano una chiave di accesso gratuita, già inserita nel programma. Se un "
              "giorno la mappa mostrasse la scritta <b>API KEY REQUIRED</b>, si può inserire una chiave nuova da "
              "<b>Impostazioni › Chiave mappe online (CARTO)</b>; la chiave si richiede gratuitamente su "
              f"{code('carto.com/basemaps/apikey')}. Lasciando il campo vuoto resta disponibile la vista satellite.")]

    # 8 ------------------------------------------------------------------------
    s += [P("10. Mappe offline", "h1"),
          P("Una mappa offline è un file salvato sul computer con la mappa stradale di una certa zona. RouteRewind "
            "la usa in automatico quando manca la connessione, e la si può scegliere in qualsiasi momento dal "
            "pulsante dei livelli. La vista satellite non è disponibile offline."),
          P("Salvare l'area del percorso", "h2"),
          steps(["Aprire il file con il percorso che interessa.",
                 "Menu <b>Mappe offline › Salva offline l'area del percorso…</b>",
                 "Indicare un nome, il dettaglio e il margine in chilometri attorno al percorso; il campo Sorgente "
                 "si lascia vuoto.",
                 "Premere <b>Calcola dimensione</b>: il programma mostra quante tessere servono e quanto spazio "
                 "occuperanno, e chiede conferma prima di scaricare.",
                 "Al termine compare il messaggio di conferma. Durante lo scaricamento <b>Annulla</b> lo interrompe "
                 "senza lasciare file a metà."]),
          figure("offline_dialog", "Impostazioni per salvare offline l'area del percorso", W * 0.75),
          table(["Dettaglio", "Cosa si vede", "Quando sceglierlo"], [
              ["Dettaglio massimo (zoom 15)", "Vie e numeri civici", "Percorsi in città o di pochi chilometri"],
              ["Strade (zoom 14)", "Tutte le strade", "Percorsi fra paesi vicini"],
              ["Strade principali e paesi (zoom 12)", "Strade principali e centri abitati",
               "Percorsi lunghi, regioni intere: occupa molto meno spazio"],
          ], [0.33, 0.3, 0.37]),
          P("Gestire le mappe salvate", "h2"),
          bullets(["<b>Mappe offline › Gestisci mappe offline…</b> (o il pulsante Mappe offline) elenca le mappe con "
                   "dimensione e data, e permette di eliminarle o di aprire la cartella in cui sono salvate;",
                   "<b>Importa mappa offline (.pmtiles)…</b> aggiunge una mappa già pronta, ad esempio di un'intera "
                   "regione, in formato PMTiles vettoriale;",
                   "<b>Passa alla mappa offline</b> la attiva subito, anche con la connessione presente; in alto "
                   "compare l'etichetta <b>Mappa offline:</b> con il nome."]),
          P("Le mappe sono salvate in " + code("%LOCALAPPDATA%\\RouteRewind\\offline") + ". Inoltre il programma "
            "conserva le mappe già viste online (fino a 512 MB), che restano visibili anche senza rete.")]

    # 9 ------------------------------------------------------------------------
    s += [P("11. Il report", "h1"),
          P("Il report riassume il periodo visualizzato in una pagina con mappa, dati principali, soste e "
            "cronologia completa dei punti. Per un report di un solo giorno o di una fascia oraria basta sceglierli "
            "prima nella barra Periodo."),
          steps(["Premere <b>Report HTML</b> (Ctrl+R) oppure <b>Report PDF</b> (Ctrl+P).",
                 "Se il segnaposto non è all'inizio, il programma chiede se includere l'intero percorso o solo la "
                 "parte dal punto attuale alla fine.",
                 "Scegliere dove salvarlo: il nome proposto contiene il nome del file aperto, la data e l'ora.",
                 "Al termine il programma chiede se aprirlo subito."]),
          table(["Formato", "Quando usarlo"], [
              ["PDF", "Stampa e allegazione agli atti; formato A4 con la mappa fissata al momento della creazione."],
              ["HTML", "Consultazione nel browser: la mappa è interattiva (zoom, satellite, clic sui punti) ma "
               "richiede Internet."],
          ], [0.18, 0.82]),
          P("Il report contiene:"),
          bullets(["file di origine, metodo di lettura, data di creazione e versione del programma;",
                   "il periodo scelto, se diverso dall'intero file;",
                   "numero di punti, inizio, fine, durata, distanza, velocità media e massima fra due punti, numero "
                   "di soste;",
                   "la mappa del percorso con colori dal blu (partenza) al rosso (arrivo);",
                   "gli eventuali avvisi della lettura;",
                   "l'elenco delle soste con arrivo, partenza, durata e posizione, segnate in rosso anche sulla "
                   "mappa;",
                   "la tabella di tutti i punti con data e ora, coordinate, distanza dal precedente, distanza "
                   "progressiva, velocità e un collegamento per aprire il punto in Google Maps."]),
          figure("report", "Esempio di report in formato HTML", W * 0.85)]

    # 10 -----------------------------------------------------------------------
    faq = [
        ("Una sosta che conosco non viene segnata.",
         "Controllare in Impostazioni › Soste… durata minima e distanza: con posizioni poco precise conviene "
         "aumentare la distanza. Se il file registra un solo punto nel luogo della sosta, la durata non si può "
         "calcolare (capitolo 7)."),
        ("Scegliendo una fascia oraria compare «Nessun punto nel periodo scelto».",
         "In quella fascia il file non ha posizioni. Scegliere un'altra fascia, un altro giorno oppure "
         "Intera giornata."),
        ("Il programma non si avvia.",
         "Nella versione portatile, verificare che RouteRewind.exe si trovi ancora insieme alla cartella "
         "<b>_internal</b>. Nella versione del Microsoft Store, ripristinarla da Impostazioni › App › App installate › "
         "RouteRewind › tre puntini › Opzioni avanzate › <b>Ripristina</b>; se non basta, disinstallarla e "
         "reinstallarla."),
        ("La mappa resta grigia.",
         "Manca la connessione a Internet o un firewall blocca i server delle mappe. Si può usare una mappa offline "
         "salvata in precedenza (capitolo 10)."),
        ("Sulla mappa compare la scritta «API KEY REQUIRED».",
         "La chiave della mappa stradale non è più valida: inserirne una nuova da Impostazioni › Chiave mappe "
         "online (capitolo 9). La vista satellite funziona comunque."),
        ("Il programma dice «Nessuna coordinata trovata nel file».",
         "Se è un PDF, controllare che il testo sia selezionabile: le scansioni vanno prima passate all'OCR. Negli "
         "altri casi verificare che le coordinate abbiano i decimali (ad esempio 40,7835 e non 40)."),
        ("Gli orari sono spostati di una o due ore.",
         "Il file riporta gli orari in UTC (tipico di GPX, KML e NMEA) e RouteRewind li mostra nell'ora locale del "
         "computer, compresa l'ora legale. Controllare il fuso orario impostato in Windows."),
        ("Giorno e mese risultano invertiti.",
         "Le date ambigue come 03/04/2026 sono lette come 3 aprile. Se il file usa il formato americano, conviene "
         "convertire le date in Excel prima di aprirlo."),
        ("Trascinando un file nella finestra non succede nulla.",
         "Succede quando RouteRewind è stato avviato come amministratore: Windows non consente di trascinare file "
         "da Esplora file a un programma con privilegi più alti. Riaprirlo normalmente oppure usare <b>Apri</b>."),
        ("La velocità massima nel report è irrealistica.",
         "È calcolata fra due punti consecutivi: un errore di posizione del GPS, o due punti con orari molto "
         "vicini, producono valori anomali. La velocità media sull'intero percorso non ne risente."),
        ("La mappa offline non viene usata.",
         "Viene scelta in automatico quella che copre il centro della mappa. Se il percorso è fuori dall'area "
         "salvata, sceglierla dal pulsante dei livelli o salvare l'area del nuovo percorso."),
        ("Windows mostra un avviso al primo avvio.",
         "Succede solo con la versione portatile, che non è firmata digitalmente: premere Ulteriori informazioni e "
         "poi Esegui comunque, oppure installare la versione del Microsoft Store."),
        ("Il pulsante Guida dice che la guida non è stata trovata.",
         "Nella versione portatile il file Guida_RouteRewind.pdf deve trovarsi nella stessa cartella di "
         "RouteRewind.exe."),
    ]
    s += [P("12. Salvare e riaprire l'analisi", "h1"),
          P("<b>Salva analisi</b> (Ctrl+S) crea un file con estensione <b>.rrw</b> che contiene tutti i punti letti "
            "dal file di partenza, il periodo scelto, la posizione del segnaposto, la modalità e la velocità "
            "dell'animazione. Riaprendolo si ritrova tutto com'era, anche se il file originale è stato spostato o "
            "cancellato, e senza attendere una nuova lettura."),
          steps(["Premere <b>Salva analisi</b> e scegliere nome e cartella. Il nome proposto è quello del file "
                 "aperto.",
                 "Per riaprirla: <b>Apri</b>, trascinamento nella finestra oppure doppio clic sul file .rrw (con la "
                 "versione del Microsoft Store).",
                 "Dopo una modifica, ad esempio un altro periodo, premere di nuovo Salva analisi: viene proposto lo "
                 "stesso file, che si può sovrascrivere."]),
          box("Il file .rrw contiene le posizioni in chiaro: va trattato con la stessa riservatezza del file da cui "
              "sono state ricavate. Le impostazioni delle soste non sono salvate nell'analisi, ma nel programma.")]

    contact = P("Per segnalazioni e suggerimenti: " + code("giovanni.ciccarese84@gmail.com") +
                " oppure le segnalazioni (Issues) del progetto su GitHub.")
    for k, (q, a) in enumerate(faq):
        block = [P(q, "faq"), P(a)]
        if k == 0:
            block = [P("13. Domande frequenti", "h1")] + block
        if k == len(faq) - 1:
            block += [Spacer(1, 6), contact]
        s += [KeepTogether(block)]
    doc.build(s)
    print("Creato", OUT)


if __name__ == "__main__":
    build()
