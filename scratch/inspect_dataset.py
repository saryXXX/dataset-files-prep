import os
import re
import csv
import json
import zipfile
import xml.etree.ElementTree as ET

DATASET_DIR = r"C:\Users\Sary\Desktop\dataset"
OUTPUT_FILE = r"C:\Users\Sary\.gemini\antigravity-ide\brain\094948fc-99ee-4110-a769-7138a0e046af\scratch\dataset_summary.json"

def get_col_letter(ref):
    match = re.match(r'^([A-Z]+)', ref)
    return match.group(1) if match else ''

def parse_xlsx(file_path):
    try:
        with zipfile.ZipFile(file_path, 'r') as z:
            # 1. Read shared strings
            shared_strings = []
            if 'xl/sharedStrings.xml' in z.namelist():
                ss_content = z.read('xl/sharedStrings.xml')
                root = ET.fromstring(ss_content)
                ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                for si in root.findall('.//ns:si', ns):
                    t_elems = si.findall('.//ns:t', ns)
                    text = "".join([t.text for t in t_elems if t.text is not None])
                    shared_strings.append(text)
            
            # 2. Find worksheet names
            sheets = []
            if 'xl/workbook.xml' in z.namelist():
                wb_content = z.read('xl/workbook.xml')
                root = ET.fromstring(wb_content)
                ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                for sheet in root.findall('.//ns:sheet', ns):
                    sheets.append(sheet.get('name'))
            
            # 3. Parse sheet1.xml to get sample rows
            rows_data = []
            sheet_file = 'xl/worksheets/sheet1.xml'
            # If there's no sheet1.xml, try to find any sheet xml
            if sheet_file not in z.namelist():
                sheet_xmls = [x for x in z.namelist() if x.startswith('xl/worksheets/sheet') and x.endswith('.xml')]
                if sheet_xmls:
                    sheet_file = sheet_xmls[0]
            
            if sheet_file in z.namelist():
                ws_content = z.read(sheet_file)
                root = ET.fromstring(ws_content)
                ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                
                for r_elem in root.findall('.//ns:row', ns)[:10]: # read first 10 rows
                    row_vals = {}
                    for c_elem in r_elem.findall('ns:c', ns):
                        cell_ref = c_elem.get('r')
                        cell_type = c_elem.get('t')
                        val_elem = c_elem.find('ns:v', ns)
                        val = ""
                        if val_elem is not None and val_elem.text is not None:
                            val = val_elem.text
                            if cell_type == 's':
                                try:
                                    val = shared_strings[int(val)]
                                except (IndexError, ValueError):
                                    pass
                        row_vals[cell_ref] = val
                    rows_data.append(row_vals)
            
            # Convert to list of rows sorted by col
            col_letters = set()
            for r in rows_data:
                for ref in r.keys():
                    col_letters.add(get_col_letter(ref))
            
            sorted_cols = sorted(list(col_letters), key=lambda x: (len(x), x))
            
            table = []
            for r in rows_data:
                row_list = []
                for col in sorted_cols:
                    val = ""
                    for ref, v in r.items():
                        if get_col_letter(ref) == col:
                            val = v
                            break
                    row_list.append(val)
                table.append(row_list)
                
            return {
                'sheets': sheets,
                'sample_rows': table,
                'cols': sorted_cols,
                'error': None
            }
    except Exception as e:
        return {
            'sheets': [],
            'sample_rows': [],
            'cols': [],
            'error': str(e)
        }

def inspect_text_file(file_path):
    try:
        # read the first few lines
        lines = []
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for _ in range(15):
                line = f.readline()
                if not line:
                    break
                lines.append(line.strip())
        
        # detect delimiter (comma, semicolon, tab)
        delimiter = None
        if lines:
            first_line = lines[0]
            for d in [';', ',', '\t']:
                if d in first_line:
                    # verify if it splits into multiple fields consistently
                    parts = first_line.split(d)
                    if len(parts) > 1:
                        delimiter = d
                        break
        
        parsed_rows = []
        if delimiter and lines:
            for line in lines[:10]:
                parsed_rows.append(line.split(delimiter))
        else:
            for line in lines[:10]:
                parsed_rows.append([line])
                
        # count lines
        total_lines = 0
        with open(file_path, 'rb') as f:
            for _ in f:
                total_lines += 1
                
        return {
            'sample_rows': parsed_rows,
            'delimiter': delimiter,
            'total_rows': total_lines,
            'error': None
        }
    except Exception as e:
        return {
            'sample_rows': [],
            'delimiter': None,
            'total_rows': 0,
            'error': str(e)
        }

def main():
    if not os.path.exists(DATASET_DIR):
        print(f"Dataset directory {DATASET_DIR} does not exist.")
        return
        
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    files = os.listdir(DATASET_DIR)
    summary = []
    
    for i, file_name in enumerate(files):
        file_path = os.path.join(DATASET_DIR, file_name)
        if not os.path.isfile(file_path):
            continue
            
        size = os.path.getsize(file_path)
        ext = os.path.splitext(file_name)[1].lower()
        
        print(f"[{i+1}/{len(files)}] Inspecting: {file_name} ({size} bytes)")
        
        file_info = {
            'filename': file_name,
            'size_bytes': size,
            'extension': ext,
            'type': 'unknown'
        }
        
        if ext == '.xlsx':
            file_info['type'] = 'xlsx'
            xlsx_data = parse_xlsx(file_path)
            file_info.update(xlsx_data)
        elif ext == '.xls':
            file_info['type'] = 'xls'
            # Can't easily parse XLS without xlrd (which isn't installed), so just note it
            file_info['error'] = 'Binary XLS file format (needs xlrd/pandas)'
        elif ext == '.csv':
            file_info['type'] = 'csv'
            csv_data = inspect_text_file(file_path)
            file_info.update(csv_data)
        elif ext in ['.png', '.jpg', '.jpeg']:
            file_info['type'] = 'image'
        elif ext == '.pdf':
            file_info['type'] = 'pdf'
        else:
            # check if it is text
            is_text = True
            try:
                with open(file_path, 'rb') as f:
                    chunk = f.read(1024)
                    if b'\x00' in chunk:
                        is_text = False
            except Exception:
                is_text = False
                
            if is_text:
                file_info['type'] = 'text_no_ext'
                txt_data = inspect_text_file(file_path)
                file_info.update(txt_data)
            else:
                file_info['type'] = 'binary_no_ext'
                
        summary.append(file_info)
        
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
        
    print(f"Summary written to {OUTPUT_FILE}")

if __name__ == '__main__':
    main()
