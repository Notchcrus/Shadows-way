import csv,json,html,xml.etree.ElementTree as ET

def export(path, rows, headers):
    ext=path.rsplit('.',1)[-1].lower()
    if ext in ('txt','csv'):
        with open(path,'w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f,delimiter='\t' if ext=='txt' else ','); w.writerow(headers)
            for row in rows:
                if ext=='csv':
                    row=[("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for v in row]
                w.writerow(row)
    elif ext=='json':
        with open(path,'w',encoding='utf-8') as f: json.dump([dict(zip(headers,r)) for r in rows],f,ensure_ascii=False,indent=2)
    elif ext=='xml':
        root=ET.Element('files')
        for r in rows:
            item=ET.SubElement(root,'file')
            for k,v in zip(('name','path','created','size','modified'),r): ET.SubElement(item,k).text=str(v)
        ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
    elif ext=='html':
        with open(path,'w',encoding='utf-8') as f:
            f.write('<!doctype html><meta charset="utf-8"><title>Shadows way</title><style>body{font:15px system-ui}td,th{padding:8px;border:1px solid #ccc}table{border-collapse:collapse}</style><table>')
            for row,tag in [(headers,'th')]+[(r,'td') for r in rows]: f.write('<tr>'+''.join(f'<{tag}>{html.escape(str(v))}</{tag}>' for v in row)+'</tr>')
            f.write('</table>')
    elif ext=='xlsx':
        from openpyxl import Workbook
        w=Workbook(write_only=True); s=w.create_sheet('Files')
        from openpyxl.cell import WriteOnlyCell
        for row in [headers]+list(rows):
            cells=[]
            for v in row:
                c=WriteOnlyCell(s,value=v)
                if isinstance(v,str): c.data_type='s'
                cells.append(c)
            s.append(cells)
        w.save(path)
    else: raise ValueError(ext)
