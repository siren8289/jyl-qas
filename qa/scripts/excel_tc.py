"""Read the six-column TC sheet and edit only result-cell XML in an existing XLSX."""
# 기존 6열 Excel 양식(Test_Cases 탭)을 읽고, 실행 후 결과 칸(F열) XML만 수정하는 모듈입니다.
# 외부 라이브러리(openpyxl 등) 없이 Python 표준 라이브러리(zipfile, xml.etree.ElementTree, re)만 사용합니다.
from pathlib import PurePosixPath
from types import SimpleNamespace
import io
import re
import xml.etree.ElementTree as ET
import zipfile

# OOXML(엑셀 .xlsx 내부 XML)에서 사용하는 기본 네임스페이스 URI
S = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'

# Test_Cases 시트 1행에 반드시 존재해야 하는 6개 열 헤더 순서
HEADERS = ('ID', '분류', '목적', '절차', '기대 결과', '결과')

# F열 결과 셀(<c ...>...</c> 또는 <c .../>)만 정규식으로 찾아 치환하기 위한 패턴
# (XML 전체를 다시 직렬화하지 않고 기존 서식·속성·줄바꿈을 최대한 보존하기 위함)
CELL = re.compile(rb'<(?P<ns>[A-Za-z_][\w.-]*:|)c(?=[\s>])(?P<attrs>[^>]*?)(?:\s*/>|>(?P<body>.*?)</(?P=ns)c>)', re.S)
REF = re.compile(rb'\br="(F[0-9]+)"')
CELL_TYPE = re.compile(rb'\s+t="[^"]*"')


def layout(book):
    """기존 .xlsx 파일에서 Test_Cases 시트 XML 경로·바이트와 TC 목록을 읽어 반환합니다."""
    with zipfile.ZipFile(book) as archive:
        # 1. workbook.xml에서 'Test_Cases' 이름의 시트와 관계 ID(r:id)를 찾음
        wb = ET.fromstring(archive.read('xl/workbook.xml'))
        sheet = next((n for n in wb.iter(S+'sheet') if n.get('name') == 'Test_Cases'), None)
        if sheet is None:
            raise ValueError('Excel must have a Test_Cases sheet; use the original six-column template')

        # 2. workbook.xml.rels에서 해당 r:id가 가리키는 실제 워크시트 XML 파일 경로를 찾음
        rels = ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))
        target = next((n.get('Target') for n in rels if n.get('Id') == sheet.get(R+'id')), None)
        if not target:
            raise ValueError('Excel Test_Cases worksheet is missing')
        part = target.lstrip('/') if target.startswith('/') else str(PurePosixPath('xl') / target)
        xml = archive.read(part)

        # 3. 엑셀이 문자열을 별도 테이블(sharedStrings.xml)에 저장한 경우 인덱스 해석용 목록을 미리 로드
        strings = []
        if 'xl/sharedStrings.xml' in archive.namelist():
            strings = [''.join(t.text or '' for t in si.iter(S+'t'))
                       for si in ET.fromstring(archive.read('xl/sharedStrings.xml')).iter(S+'si')]

    entries = {}
    # 4. 워크시트 내 각 행(<row>)을 순회하며 A~F열 값을 추출
    for row in ET.fromstring(xml).iter(S+'row'):
        number = row.get('r', '')
        cells = {c.get('r'): c for c in row.findall(S+'c')}

        def value(col):
            """지정된 열(A~F)의 셀 값을 inlineStr / sharedStrings / 일반 텍스트 방식으로 읽어 반환"""
            cell = cells.get(col+number)
            if cell is None:
                return ''
            if cell.get('t') == 'inlineStr':
                return ''.join(t.text or '' for t in cell.iter(S+'t')).strip()
            v = cell.findtext(S+'v') or ''
            return (strings[int(v)] if v and cell.get('t') == 's' else v).strip()

        values = tuple(value(col) for col in 'ABCDEF')

        # 1행은 고정 6열 헤더가 정확히 일치하는지 검증
        if number == '1':
            if values != HEADERS:
                raise ValueError('Excel Test_Cases headers must be: ' + ' / '.join(HEADERS))
            continue

        # A열(ID)이 비어 있는 빈 행은 건너뜀
        if not values[0]:
            continue
        if values[0] in entries:
            raise ValueError('Duplicate Excel TC_ID: ' + values[0])

        # F열(결과) 셀이 실제로 존재하고 수식(<f>)이 아닌지 확인 (수식이나 누락 셀 덮어쓰기 방지)
        result = cells.get('F'+number)
        if result is None or result.find(S+'f') is not None:
            raise ValueError('Excel requires an existing, editable result cell at F'+number)

        # TC ID별로 결과 셀 좌표(ref), 분류, 목적, 절차, 기대 결과, 현재 상태를 저장
        entries[values[0]] = SimpleNamespace(ref='F'+number, category=values[1],
                                             purpose=values[2], steps=values[3],
                                             expected=values[4], status=values[5])
    if not entries:
        raise ValueError('No TC entries in Excel Test_Cases')
    return part, xml, entries


def updated_xlsx(book, rows):
    """실행 결과(rows) 중 기존 Excel 상태와 달라진 F열 셀만 치환한 새 .xlsx 바이트를 반환합니다."""
    part, xml, entries = layout(book)

    # 기존 상태와 동일한 행은 건너뛰고, 상태가 바뀐 TC의 셀 좌표(F2 등) -> 새 상태 매핑 생성
    changes = {entries[r['TC_ID']].ref.encode(): r['FINAL_STATUS'].encode('ascii')
               for r in rows if r['TC_ID'] in entries
               and entries[r['TC_ID']].status != r['FINAL_STATUS']}

    # 변경된 셀이 하나도 없으면 None을 반환해 원본 Excel 파일을 다시 쓰지 않음
    if not changes:
        return None
    replaced = set()

    def replace(match):
        """정규식으로 찾은 <c> 태그 중 변경 대상 F열 셀의 값만 교체(기존 스타일 속성 s 등은 유지)"""
        attrs = match['attrs']
        address = REF.search(attrs)
        if not address or address[1] not in changes:
            return match[0]
        ref = address[1]
        replaced.add(ref)
        ns = match['ns']
        body = match['body'] or b''
        # 원래 t="str" 단순 값 셀이면 형태를 그대로 유지해 값만 교체
        if b' t="str"' in attrs and re.fullmatch(rb'<'+ns+rb'v>[^<]*</'+ns+rb'v>',body):
            return b'<'+ns+b'c'+attrs+b'><'+ns+b'v>'+changes[ref]+b'</'+ns+b'v></'+ns+b'c>'
        # sharedStrings(t="s")나 빈 셀 등은 inlineStr로 안전하게 저장해 sharedStrings.xml 수정 없이 반영
        return (b'<'+ns+b'c'+CELL_TYPE.sub(b'', attrs)+b' t="inlineStr"><'+ns+b'is><'+ns+b't>'
                +changes[ref]+b'</'+ns+b't></'+ns+b'is></'+ns+b'c>')

    edited = CELL.sub(replace, xml)
    # 요청한 모든 변경 대상 셀이 실제로 교체되었는지 검증 (하나라도 누락되면 원본 보존)
    if replaced != changes.keys():
        raise ValueError('Could not update all Excel result cells; original preserved')

    # .xlsx(ZIP) 내부에서 Test_Cases 시트 XML만 교체하고 Summary 수식·서식 등 다른 모든 파일은 원본 그대로 복사
    output = io.BytesIO()
    with zipfile.ZipFile(book) as src, zipfile.ZipFile(output, 'w') as dst:
        for item in src.infolist():
            dst.writestr(item, edited if item.filename == part else src.read(item.filename))
    return output.getvalue()
