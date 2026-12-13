"""Open a .docx in headless LibreOffice, update the table of contents and
fields, then save it again as .docx and/or export a PDF.
Usage: python3 lo_update.py in.docx [out.docx] [out.pdf]
"""
import subprocess
import sys
import time
from pathlib import Path

import uno
from com.sun.star.beans import PropertyValue


def prop(name, value):
    p = PropertyValue()
    p.Name, p.Value = name, value
    return p


src, outs = Path(sys.argv[1]).resolve(), [Path(a).resolve() for a in sys.argv[2:]]
proc = subprocess.Popen(["soffice", "--headless", "--norestore", "--nologo",
                         '--accept=socket,host=127.0.0.1,port=2002;urp;'])
ctx = None
for _ in range(60):
    try:
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
        ctx = resolver.resolve("uno:socket,host=127.0.0.1,port=2002;urp;StarOffice.ComponentContext")
        break
    except Exception:
        time.sleep(1)
desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
doc = desktop.loadComponentFromURL(src.as_uri(), "_blank", 0, (prop("Hidden", True),))
for _ in range(2):
    idx = doc.getDocumentIndexes()
    for i in range(idx.getCount()):
        idx.getByIndex(i).update()
    doc.getTextFields().refresh()
    doc.refresh()
for out in outs:
    if out.suffix == ".pdf":
        doc.storeToURL(out.as_uri(), (prop("FilterName", "writer_pdf_Export"),))
    else:
        doc.storeToURL(out.as_uri(), (prop("FilterName", "MS Word 2007 XML"),))
    print("wrote", out)
doc.close(True)
try:
    desktop.terminate()
except Exception:
    pass
proc.wait(timeout=30)
