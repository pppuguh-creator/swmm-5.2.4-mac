"""Help viewer. Texts are original; property tables and engine messages are taken from the program's own tables."""
import json, pathlib, html
from PySide6.QtCore import Qt; from PySide6.QtWidgets import *
from .project import T
MSGS=json.loads((pathlib.Path(__file__).with_name('res')/'messages.json').read_text())
CSS='<style>h2{color:#003c8c} h3{color:#003c8c;margin-top:14px} td,th{padding:3px 8px;vertical-align:top} th{background:#e6eef7;text-align:left}</style>'
def table(H,R): e=html.escape; return '<table border="1" cellspacing="0" style="border-color:#c8c8c8">'+'<tr>'+''.join(f'<th>{e(h)}</th>' for h in H)+'</tr>'+''.join('<tr>'+''.join(f'<td>{c if c.startswith("<") else e(c)}</td>' for c in r)+'</tr>' for r in R)+'</table>'
def ul(*a): return '<ul>'+''.join(f'<li>{x}</li>' for x in a)+'</ul>'
def ol(*a): return '<ol>'+''.join(f'<li>{x}</li>' for x in a)+'</ol>'
def link(t,n=None): return f'<a href="{t}">{n or TOPICS[t][0]}</a>'
P=lambda *a:''.join(f'<p>{x}</p>' for x in a)
TOPICS={
'howdoi':('How do I…',lambda:
 '<h3>Create a project</h3>'+ol('Choose <b>File | New</b>, then set flow units and offsets on the status bar and object defaults with <b>Project | Defaults</b>.','Optionally load a picture behind the map with <b>View | Backdrop | Load</b>.','Pick a category in the Project browser (for example Subcatchments) and press <b>+</b>, then draw on the map.','Double-click an object to edit its properties.')
 +'<h3>Draw objects</h3>'+ul('<b>Subcatchment</b>: click each corner; double-click, press Enter or right-click to finish.','<b>Nodes and rain gages</b>: click the position.','<b>Links</b>: click the start node, any bends, then the end node.','<b>Labels</b>: click a position and type the text. Press Esc to cancel any drawing.')
 +'<h3>Change shapes</h3>'+ul('Drag a selected node, gage, label or subcatchment to move it.','Choose the vertex tool to move, add or delete the bends of a link or the corners of a subcatchment (right-click shows the commands).')
 +'<h3>Edit many objects at once</h3>'+P('Select a region with <b>Edit | Select Region</b>, then choose <b>Edit | Group Edit</b> or <b>Group Delete</b>.')
 +'<h3>Run a simulation</h3>'+P('Set dates and time steps under <b>Options</b> in the Project browser, then choose <b>Project | Run Simulation</b> or the lightning button. A flag on the status bar shows whether results are up to date.')
 +'<h3>See results</h3>'+ul('On the <b>Map</b> page choose a theme for subcatchments, nodes and links and move through time.','Use the <b>Report</b> menu for the status report, summary tables, graphs, tables, profile plots and statistics.','Right-click a graph, or choose <b>Report | Customize</b>, to change its appearance. Drag a rectangle to zoom in and drag to the left to reset.')
 +'<h3>Compare with measurements</h3>'+P('Register calibration files with <b>Project | Calibration Data</b>. A time series graph with one series then also shows the observed points.')),
'whatsnew':("What's New",lambda:P('This program is an independent version of the SWMM 5.2 user interface for macOS. It computes with the original SWMM 5.2.4 engine and reads and writes the same project files.')+'<h3>Features of SWMM 5.2</h3>'+ul('Street cross-sections and storm drain inlets with capture analysis.','Storage units with conical, paraboloid and pyramidal shapes.','Storage shape preview and variable speed pumps (Type 5).','Named variables and expressions in control rules.')+'<h3>Differences from the Windows program</h3>'+ul('Vector copies of graphs and maps are PDF instead of Windows metafiles.','The print window is that of macOS.')),
'shortcuts':('Keyboard Shortcuts',lambda:table(('Key','Action'),[('Ctrl/⌘ N, O, S','New, open and save project'),('Ctrl/⌘ C','Copy the active window'),('Ctrl/⌘ F','Find an object, or text in the status report'),('Ctrl/⌘ A','Select all'),('F1','Help on the current window'),('Insert','Add an object of the current category (Project browser)'),('Delete','Delete the selected object'),('Return','Edit the selected object, or finish a polygon'),('Esc','Cancel drawing, or close a dialog'),('Page Up / Page Down','Previous or next object of the same type in the Property Editor'),('+ / −','Zoom the map in or out'),('Shift + drag','Pan the map')])),
'units':('Units of Measurement',lambda:P('The flow units decide the unit system: CFS, GPM and MGD use US customary units; CMS, LPS and MLD use metric units.')+table(('Quantity','US customary','SI metric'),[('Area (subcatchment)','acres','hectares'),('Area (storage unit)','square feet','square meters'),('Area (ponding)','square feet','square meters'),('Capillary suction','inches','millimeters'),('Concentration','mg/L, ug/L, #/L','mg/L, ug/L, #/L'),('Decay constant (infiltration)','1/hours','1/hours'),('Decay constant (pollutants)','1/days','1/days'),('Depression storage','inches','millimeters'),('Depth, diameter, elevation, length','feet','meters'),('Evaporation','inches/day','millimeters/day'),('Flow','CFS, GPM, MGD','CMS, LPS, MLD'),('Hydraulic conductivity','inches/hour','millimeters/hour'),('Infiltration rate','inches/hour','millimeters/hour'),("Manning's n",'seconds/meter^1/3','seconds/meter^1/3'),('Pollutant buildup','mass/acre or mass/curb length','mass/hectare or mass/curb length'),('Rainfall intensity','inches/hour','millimeters/hour'),('Rainfall volume','inches','millimeters'),('Slope','percent','percent'),('Street cleaning interval','days','days'),('Volume','cubic feet','cubic meters'),('Width','feet','meters')])),
'errors':('Error and Warning Messages',lambda:P('Messages appear in the Status Report when input is inconsistent or a run cannot finish. The symbol … stands for the name of the object concerned.')+'<h3>Errors</h3>'+table(('Code','Message'),[(k,v.split(':',1)[-1].strip() if v.startswith('ERROR') else v) for k,v in MSGS['errors'].items()])+'<h3>Warnings</h3>'+table(('Code','Message'),[(a.split()[-1],b) for a,b in MSGS['warnings']])),
'tutorial':('Tutorial: a first drainage model',lambda:P('This lesson builds a small model with one subcatchment, two junctions, two conduits and an outfall.')+ol(
 '<b>Defaults.</b> Choose <b>File | New</b> and <b>Project | Defaults</b>. On <i>ID Labels</i> enter the prefixes S, J, C and O. On <i>Nodes/Links</i> set the conduit geometry to a circular pipe of 1 ft and the routing method to Dynamic Wave.',
 '<b>Subcatchment.</b> Select <i>Hydrology | Subcatchments</i>, press <b>+</b>, click four corners on the map and press Enter.',
 '<b>Nodes.</b> Add two junctions and one outfall under <i>Hydraulics | Nodes</i>.','<b>Conduits.</b> Add conduits J1–J2 and J2–O1 by clicking the nodes.',
 '<b>Rain gage.</b> Add a rain gage. Under <i>Time Series</i> add TS1 with, for example, 0:00 0; 1:00 0.5; 2:00 1.0; 3:00 0.25; 4:00 0. In the gage set Data Source to TIMESERIES, Series Name to TS1, Rain Format to INTENSITY and Time Interval to 1:00.',
 '<b>Properties.</b> Double-click the subcatchment: set Rain Gage, Outlet J1, Area 4, Width 400, Slope 0.5 and Imperviousness 50. Give the nodes falling invert elevations (96, 90 and 85) and a maximum depth of 4.',
 '<b>Options.</b> Under <i>Options | Dates</i> simulate 12 hours; under <i>Time Steps</i> use a reporting step of 15 minutes and a routing step of 20 seconds.',
 '<b>Run.</b> Press the lightning button. Continuity errors should be a few percent at most.',
 '<b>Results.</b> Choose <b>Report | Graph | Profile</b>, enter J1 and O1, press <i>Find Path</i> and OK. Move the time slider on the Map page to see the water level change.')+P('A ready model is available from <b>Help | Welcome Screen</b> under sample projects.')),
'inlets':('Tutorial: street inlets',lambda:P('Street inlets divert runoff flowing in a street or channel into a sewer below.')+ol('Create a street cross-section under <i>Hydraulics | Streets</i>.','Draw the street as conduits and choose the shape STREET with that cross-section.','Draw the sewer below it as separate nodes and conduits.','Create an inlet design under <i>Hydraulics | Inlets</i>: grate, curb opening, combination, slotted drain, drop inlet or a custom capture curve.','Edit the street conduit, click <b>Inlets</b> and select the design, the sewer node that receives the captured flow, the number of inlets, clogging and the placement (on grade, on sag or automatic).','Run the model. The <b>Street Flow</b> table of the Summary Results shows spread, depth and captured flow.')),
'menus':('The main window',lambda:ul('<b>Project browser</b> (left): categories of objects on top, objects of the selected category below, with buttons to add, delete, edit, move and sort.','<b>Map browser</b> (left, second tab): map themes, time period and animation.','<b>Study Area Map</b>: draws the network; the vertical toolbar has select, vertex, region, pan, zoom, full extent and measure tools.','<b>Status bar</b>: automatic conduit length, offset convention, flow units, run status, zoom level and coordinates. Click the first three to change them.')),
}
def pt(n): return lambda:P(f'Properties shown in the Property Editor:')+table(('Property','Meaning'),[(p['Name'],h.replace('\n',' ')) for p,h in zip(T[n+'Props'],T[n+'Hint'])])
PROPT={'Raingage':'Rain Gage','Subcatch':'Subcatchment','Junction':'Junction','Outfall':'Outfall','Divider':'Flow Divider','Storage':'Storage Unit','Conduit':'Conduit','Pump':'Pump','Orifice':'Orifice','Weir':'Weir','Outlet':'Outlet','Label':'Map Label'}
for k,n in PROPT.items(): TOPICS[k]=(n+' Properties',pt(k))
FORMS={
'Daquifer':('Aquifer Editor',['An aquifer describes the soil below subcatchments whose groundwater flow is simulated. Porosity must exceed field capacity, which must exceed the wilting point.','The bottom elevation, water table and moisture can be overridden for each subcatchment in the Groundwater Flow Editor.']),
'Dbackdim':('Backdrop Dimensions',['Enter the map coordinates of the lower left and upper right corners of the backdrop. <i>Scale Map to Backdrop Image</i> also moves all objects.']),
'Dbackdrp':('Backdrop Image Selector',['Select a picture (PNG, JPG, BMP) and optionally a world file with its coordinates.']),
'Dcalib1':('Calibration Data',['For every measured variable choose a text file. Each location starts with a line holding its object name, followed by lines with day number (or date), time and value.']),
'Dchart':('Graph Options',['General colors and title, axis scales and titles, legend, and the line, marker or fill style of each series. Check <i>Make these the default options</i> to use them for new graphs.']),
'Dclimate':('Climatology Editor',['Temperature, evaporation, wind speed, snow melt, areal depletion and monthly climate adjustments. Temperature and wind can come from a climate file; evaporation from constants, monthly values, a time series, the climate file or computed temperatures.']),
'Dcombine':('Combine Interface Files',['Adds the flows and pollutant loads of two routing interface files into one.']),
'Dcontrol':('Control Rules Editor',['Rules change pumps, orifices, weirs and outlets while the simulation runs.','<pre>RULE R1\nIF NODE ST1 DEPTH > 5\nAND SIMULATION TIME > 1:00\nTHEN PUMP P1 STATUS = ON\nELSE PUMP P1 STATUS = OFF\nPRIORITY 1</pre>','Lines that start with a semicolon are comments. VARIABLE and EXPRESSION statements may precede the rules.']),
'Dcopy':('Copy',['Copies the active window to the clipboard or a file, as picture, PDF or text.']),
'Dcurve':('Curve Editor',['X-values must increase from row to row. <i>Load</i> and <i>Save</i> exchange the table with a text file and <i>View</i> plots it.']),
'Dpattern':('Time Pattern Editor',['Multipliers applied to dry weather flow and other base values: monthly, daily, hourly or weekend hourly.']),
'Dtseries':('Time Series Editor',['Enter dates (month/day/year), times and values. Without dates, times count from the start of the simulation. Data may also be read from an external file.']),
'Ddefault':('Project Defaults',['Name prefixes for new objects, default subcatchment, node and link properties.']),
'Devents':('Routing Events',['Flow routing is computed only during these periods; outside them the runoff leaves the system directly.']),
'Dgrouped':('Group Editor',['Replaces, multiplies or adds to one property of all objects in the selected region, optionally only for those with a given tag.']),
'Dgwater':('Groundwater Flow Editor',['Links a subcatchment to an aquifer and a receiving node. Flow = A1·(Hgw−H*)^B1 − A2·(Hsw−H*)^B2 + A3·Hgw·Hsw. Custom equations can be added.']),
'Dgweqn':('Groundwater Equation',['Available variables include Hgw, Hsw, Hcb, Hgs, Phi, Theta, Ks, K, Fi, Fu and A.']),
'Diface':('Interface File',['Interface files save or reuse rainfall, runoff, hot start, RDII and routing data.']),
'Dinfil':('Infiltration Editor',['Parameters of the infiltration method. A method different from the project default can be chosen here.']),
'Dinflows':('Inflows',['External flows at a node: direct inflow from a time series, dry weather flow with patterns, and rainfall dependent infiltration/inflow.']),
'Dinlet':('Inlet Structure Editor',['Dimensions of grate, curb, slotted or custom inlets.']),'Dinletusage':('Inlet Usage Editor',['Assigns an inlet design and a capture node to a street conduit or channel.']),
'Dlanduse':('Land Use Editor',['Street sweeping, pollutant buildup and washoff functions of a land use.']),
'Dlid':('LID Control Editor',['Layers of a low impact development control: surface, pavement, soil, storage, drain or drainage mat, depending on its type.']),'Dlidgroup':('LID Controls',['LID controls used in the subcatchment.']),'Dlidusage':('LID Usage Editor',['Area, number of units, width, initial saturation and the percentage of runoff treated.']),
'Dloads':('Initial Buildup',['Pollutant mass per unit area at the start of the simulation; replaces the buildup computed from antecedent dry days.']),
'Dmap':('Map Options',['Sizes, colors, labels, symbols, flow arrows and background of the map.']),'Dmapdim':('Map Dimensions',['Map coordinates of the drawing area and its units. <i>Re-compute all lengths and areas</i> updates conduits and subcatchments when Auto-Length is on.']),'Dmapexp':('Map Export',['Writes the map as text (.map), PDF or DXF.']),
'Doptions':('Simulation Options',['<b>General</b>: process models, infiltration and routing method.','<b>Dates</b>: simulation, reporting and street sweeping period.','<b>Time Steps</b>: reporting, runoff, routing and control rule steps. Dynamic wave routing usually needs 30 seconds or less.','<b>Dynamic Wave</b>: inertial terms, supercritical flow criterion, force main equation, surcharge method, variable step and convergence.','<b>Files</b>: interface files.']),
'Dpollut':('Pollutant Editor',['Units, concentrations in rain, groundwater, I&amp;I and dry weather flow, decay, co-pollutant and snow-only option.']),
'Dprefers':('Program Preferences',['Interface behaviour and number of decimals of computed results.']),
'Dproplot':('Profile Plot Options',['Colors, styles, axis titles, vertical scale and node labels of a profile plot.']),
'Dproselect':('Profile Plot Selection',['Enter a start and an end node and press <i>Find Path</i>, or build the list of links by selecting them on the map and pressing <b>+</b>. A path can be saved with the project.']),
'Dtimeplot':('Time Series Plot Selection',['Up to six series can be shown. For each choose object, variable, legend text and axis. While <i>Data Series Selection</i> is open, clicking an object on the map fills in its name.']),
'Dreport':('Report Selection',['Choose the period, time format, object category, variables and objects. Select an object on the map or in the browser and press <b>+</b> to add it.']),
'Dreporting':('Reporting Options',['Selects the objects for which time series are saved. Objects left out have no graphs or tables.']),
'Dstats':('Statistics Report',['Divides a computed time series into events and analyses the mean, peak, total, duration or time between events.','An event starts when the variable exceeds its threshold and ends when it stays below for at least the separation time.']),
'Dsnow':('Snow Pack Editor',['Melt parameters of the plowable, impervious and pervious areas and the snow removal rules.']),
'Dstorage':('Storage Shape Editor',['Surface area as function of depth: elliptical cylinder, truncated cone, elliptical paraboloid, rectangular pyramid, functional or tabular (storage curve).']),
'Dstreet':('Street Sections',['Street cross-sections with curb, gutter, slopes and backing.']),'Dstreeteditor':('Street Section Editor',['Curb height, cross slope, gutter, roughness and backing of a street.']),
'Dsubland':('Land Use Assignment',['Percent of the subcatchment covered by each land use.']),'Dtools2':('Tool Properties',['Program to start, its folder and command line. $PROJDIR, $SWMMDIR, $INPFILE, $RPTFILE, $OUTFILE and $RIFFILE are replaced by the current paths.']),
'Dtreat':('Treatment Editor',['Expression per pollutant, for example <tt>C = BOD * exp(-0.05*HRT)</tt> or <tt>R = 0.2 * R_TSS</tt>. Variables are HRT, DT, FLOW, DEPTH and AREA.']),
'Dtsect':('Transect Editor',["Stations and elevations of a natural channel, with Manning's n for left bank, right bank and channel."]),
'Dunithyd':('Unit Hydrograph Editor',['Short, medium and long term R-T-K triplets, with initial abstraction, for each month.']),
'Dxsect':('Cross-Section Editor',['Select the shape and enter its dimensions. Irregular shapes use a transect, streets a street section and custom shapes a shape curve.']),
'Dquery':('Map Query',['Highlights the objects that satisfy a condition and reports how many there are.']),'Dgrpdel':('Group Delete',['Deletes objects of the chosen types in the region, optionally only those with a given tag.']),
}
for k,(n,b) in FORMS.items(): TOPICS[k]=(n,lambda b=b:''.join(x if x.startswith('<pre>') else f'<p>{x}</p>' for x in b))
def index(): return P('Select a topic:')+'<h3>Getting started</h3>'+ul(*[link(k) for k in('menus','howdoi','tutorial','inlets','shortcuts','whatsnew')])+'<h3>Reference</h3>'+ul(*[link(k) for k in('units','errors')])+'<h3>Object properties</h3>'+ul(*[link(k) for k in PROPT])+'<h3>Editors and dialogs</h3>'+ul(*[link(k) for k in sorted(FORMS,key=lambda k:TOPICS[k][0])])
TOPICS['index']=('Help Topics',index)
class Help(QDialog):
    def __init__(s,parent):
        super().__init__(parent); s.setWindowTitle('SWMM Help'); s.resize(640,560); L=QVBoxLayout(s); L.setContentsMargins(0,0,0,0); L.setSpacing(0); H=QHBoxLayout(); H.setContentsMargins(6,6,6,6); s.v=QTextBrowser(); s.v.setOpenLinks(False); s.v.anchorClicked.connect(lambda u:s.go(u.toString())); s.h=[]
        for t,f in(('Contents',lambda:s.go('index')),('Back',s.back)): b=QPushButton(t); b.setAutoDefault(False); b.setFixedSize(80,25); b.clicked.connect(f); H.addWidget(b)
        H.addStretch(); s.e=QLineEdit(); s.e.setPlaceholderText('Search'); s.e.setFixedWidth(180); s.e.returnPressed.connect(s.search); H.addWidget(s.e); L.addLayout(H); L.addWidget(s.v)
    def go(s,t,keep=True):
        t=t if t in TOPICS else 'index'
        if keep: s.h.append(t)
        n,f=TOPICS[t]; s.v.setHtml(CSS+f'<h2>{n}</h2>'+f()); s.topic=t
    def back(s):
        if len(s.h)>1: s.h.pop(); s.go(s.h[-1],False)
    def search(s):
        q=s.e.text().strip().lower()
        if q: R=[k for k,(n,f) in TOPICS.items() if k!='index' and (q in n.lower() or q in f().lower())]; s.v.setHtml(CSS+f'<h2>Search: {html.escape(q)}</h2>'+(ul(*[link(k) for k in R]) if R else P('Nothing found.'))); s.h.append('index')
WIN=None
def show(parent,topic='index'):
    """a modal dialog can only be helped by a window of its own"""
    global WIN
    w=parent.window()
    try: ok=WIN is not None and WIN.parent() is w
    except RuntimeError: ok=False
    if not ok: WIN=Help(w)
    WIN.go(topic if topic in TOPICS else 'index'); from .dfm import front; return front(WIN)
