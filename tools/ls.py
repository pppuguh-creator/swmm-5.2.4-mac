import json,sys
F=json.load(open(sys.argv[1]))
SH={'TLabel':'L','TEdit':'E','TNumEdit':'N','TButton':'B','TComboBox':'C','TCheckBox':'X','TRadioButton':'R','TGroupBox':'G','TPanel':'P','TBitBtn':'BB','TSpeedButton':'SB','TStringGrid':'GRID','TTabSheet':'TAB','TPageControl':'PC'}
def ls(o,d=0):
    p=o['p'];c=o['c']
    if c in('TMenuItem',) and o['n'].startswith('N') and p.get('Caption')=='-': s='-'
    else:
        s=f"{o['n']}:{SH.get(c,c)}"
        g=[p.get(k) for k in('Left','Top','Width','Height')]
        if '-g' in sys.argv and any(x is not None for x in g): s+=str([x for x in g]).replace(' ','')
        cap=p.get('Caption') or p.get('Text') or p.get('EditLabel.Caption')
        if cap: s+=f" {str(cap)[:90]!r}"
        for k in('Items.Strings','Lines.Strings','Strings','Tabs.Strings','Hint','ColCount','RowCount','DropdownMenu','ImageIndex','Tag','Style','Align','Visible'):
            if k in p: s+=f" {k.split('.')[0]}={str(p[k])[:260]}"
    print(' '*d+s)
    for k in o['k']: ls(k,d+1)
for n in sys.argv[2:]:
    if n!='-g': print('##',n); ls(F[n])
