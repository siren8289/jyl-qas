"""Read the six-column TC sheet and edit only result-cell XML in an existing XLSX."""
from pathlib import PurePosixPath
from types import SimpleNamespace
import io
import re
import xml.etree.ElementTree as ET
import zipfile

S = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
HEADERS = ('ID', '분류', '목적', '절차', '기대 결과', '결과')
CELL = re.compile(rb'<(?P<ns>[A-Za-z_][\w.-]*:|)c(?=[\s>])(?P<attrs>[^>]*?)(?:\s*/>|>(?P<body>.*?)</(?P=ns)c>)', re.S)
REF = re.compile(rb'\br="(F[0-9]+)"')
CELL_TYPE = re.compile(rb'\s+t="[^"]*"')


def layout(book):
    with zipfile.ZipFile(book) as archive:
        wb = ET.fromstring(archive.read('xl/workbook.xml'))
        sheet = next((n for n in wb.iter(S+'sheet') if n.get('name') == 'Test_Cases'), None)
        if sheet is None:
            raise ValueError('Excel must have a Test_Cases sheet; use the original six-column template')
        rels = ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))
        target = next((n.get('Target') for n in rels if n.get('Id') == sheet.get(R+'id')), None)
        if not target:
            raise ValueError('Excel Test_Cases worksheet is missing')
        part = target.lstrip('/') if target.startswith('/') else str(PurePosixPath('xl') / target)
        xml = archive.read(part)
        strings = []
        if 'xl/sharedStrings.xml' in archive.namelist():
            strings = [''.join(t.text or '' for t in si.iter(S+'t'))
                       for si in ET.fromstring(archive.read('xl/sharedStrings.xml')).iter(S+'si')]
    entries = {}
    for row in ET.fromstring(xml).iter(S+'row'):
        number = row.get('r', '')
        cells = {c.get('r'): c for c in row.findall(S+'c')}
        def value(col):
            cell = cells.get(col+number)
            if cell is None:
                return ''
            if cell.get('t') == 'inlineStr':
                return ''.join(t.text or '' for t in cell.iter(S+'t')).strip()
            v = cell.findtext(S+'v') or ''
            return (strings[int(v)] if v and cell.get('t') == 's' else v).strip()
        values = tuple(value(col) for col in 'ABCDEF')
        if number == '1':
            if values != HEADERS:
                raise ValueError('Excel Test_Cases headers must be: ' + ' / '.join(HEADERS))
            continue
        if not values[0]:
            continue
        if values[0] in entries:
            raise ValueError('Duplicate Excel TC_ID: ' + values[0])
        result = cells.get('F'+number)
        if result is None or result.find(S+'f') is not None:
            raise ValueError('Excel requires an existing, editable result cell at F'+number)
        entries[values[0]] = SimpleNamespace(ref='F'+number, category=values[1],
                                             purpose=values[2], steps=values[3],
                                             expected=values[4], status=values[5])
    if not entries:
        raise ValueError('No TC entries in Excel Test_Cases')
    return part, xml, entries


def updated_xlsx(book, rows):
    part, xml, entries = layout(book)
    changes = {entries[r['TC_ID']].ref.encode(): r['FINAL_STATUS'].encode('ascii')
               for r in rows if r['TC_ID'] in entries
               and entries[r['TC_ID']].status != r['FINAL_STATUS']}
    if not changes:
        return None
    replaced = set()

    def replace(match):
        attrs = match['attrs']
        address = REF.search(attrs)
        if not address or address[1] not in changes:
            return match[0]
        ref = address[1]
        replaced.add(ref)
        ns = match['ns']
        body = match['body'] or b''
        if b' t="str"' in attrs and re.fullmatch(rb'<'+ns+rb'v>[^<]*</'+ns+rb'v>',body):
            return b'<'+ns+b'c'+attrs+b'><'+ns+b'v>'+changes[ref]+b'</'+ns+b'v></'+ns+b'c>'
        return (b'<'+ns+b'c'+CELL_TYPE.sub(b'', attrs)+b' t="inlineStr"><'+ns+b'is><'+ns+b't>'
                +changes[ref]+b'</'+ns+b't></'+ns+b'is></'+ns+b'c>')

    edited = CELL.sub(replace, xml)
    if replaced != changes.keys():
        raise ValueError('Could not update all Excel result cells; original preserved')
    output = io.BytesIO()
    with zipfile.ZipFile(book) as src, zipfile.ZipFile(output, 'w') as dst:
        for item in src.infolist():
            dst.writestr(item, edited if item.filename == part else src.read(item.filename))
    return output.getvalue()
