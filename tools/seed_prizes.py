"""Reproduce the fictional 1980s prize seed; never run during normal builds."""
from pathlib import Path
import argparse
import csv
import random


def items(text, expected):
    names=[name.strip().upper() for name in text.split('|') if name.strip()]
    assert len(names)==expected,(len(names),expected)
    return names


def catalog():
    cars=items('''Toyota Corolla|Toyota Camry|Toyota Celica|Toyota Tercel|Toyota Pickup|
Honda Civic|Honda Accord|Honda CRX|Nissan Sentra|Nissan 200SX|Nissan Pickup|
Ford Escort|Ford Tempo|Ford Mustang LX|Chevrolet Cavalier|Dodge Daytona|
Dodge Omni|Plymouth Horizon|Volkswagen Jetta|Mazda 626''',20)
    computers=items('''Apple IIe|Apple IIc|Apple IIGS|Macintosh 512K|Macintosh Plus|Macintosh SE|Macintosh II|
Commodore 64|Commodore 128|Amiga 500|Amiga 1000|Amiga 2000|Atari 800XL|Atari 130XE|
Atari 520ST|Atari 1040ST|Atari Mega ST|IBM PC|IBM PC XT|IBM PC AT|IBM PS/2 Model 30|
IBM PS/2 Model 50|Tandy 1000|Tandy 2000|Tandy Color Computer 3|TI-99/4A|
Timex Sinclair 2068|ZX Spectrum 128|ZX Spectrum +3|Amstrad CPC 6128|Amstrad PCW 8256|
BBC Micro Model B|Acorn Master 128|Acorn Archimedes A310|MSX2|NEC PC-8801|
Sharp X68000|Epson QX-10|Kaypro II|Osborne 1''',40)
    arcades=items('''Pac-Man|Ms. Pac-Man|Galaga|Donkey Kong|Donkey Kong Jr.|Donkey Kong 3|Defender|
Stargate|Joust|Robotron 2084|Sinistar|Centipede|Millipede|Tempest|Battlezone|
Missile Command|Dig Dug|Mr. Do!|Q*bert|BurgerTime|Frogger|Tron|Discs of Tron|
Star Wars|Return of the Jedi|Paperboy|Gauntlet|Gauntlet II|Marble Madness|720 Degrees|
Out Run|After Burner|Space Harrier|Hang-On|Super Hang-On|Double Dragon|Rampage|
RoadBlasters|Spy Hunter|Tapper|Track and Field|Hyper Sports|Punch-Out!!|Karate Champ|
Kung-Fu Master|Golden Axe|Ninja Turtles|Final Fight|Pole Position|Arkanoid''',50)
    electronics=items('''Sony Betamax|JVC VHS|RCA SelectaVision|Pioneer LaserDisc|Magnavox Videodisc|
C-Band Satellite|RCA Projection TV|Zenith Console TV|Sony Trinitron|Mitsubishi Big Screen|
Hitachi Projection TV|Toshiba Stereo TV|Panasonic VHS Hi-Fi|Matsushita Video Deck|
Sony Video8|JVC VHS-C Camcorder|Panasonic VHS Camera|RCA Color Video Camera|
Nakamichi Cassette|Akai Reel-To-Reel|Teac Tape Studio|Technics Turntable|Dual Turntable|
Bang & Olufsen Stereo|Marantz Hi-Fi|Pioneer Rack Stereo|Kenwood Stereo Tower|
Sansui Stereo Rack|Yamaha Hi-Fi|Harman Kardon Stereo|McIntosh Amplifier|
Klipsch Speaker Wall|JBL Studio Speakers|Bose 901 Speakers|Infinity Speaker Tower|
Philips CD Player|Sony Compact Disc|Denon CD System|Luxman Audio Rack|
Carver Stereo System|Walkman Listening Room|Sharp Boombox Wall|Toshiba Boombox|
Aiwa Cassette Wall|Sanyo Music Center|Fisher Stereo Console|Emerson Entertainment|
Memorex Tape Library|TDK Recording Studio|Maxell Tape Studio''',50)
    trips=items('''Hawaii|Tahiti|Fiji|Bermuda|Bahamas|Jamaica|Barbados|Aruba|Cancun|Acapulco|
Puerto Vallarta|Costa Rica|Rio de Janeiro|Buenos Aires|Galapagos|Alaska|Canadian Rockies|
Banff|Quebec City|New York|San Francisco|New Orleans|Las Vegas|Palm Springs|Orlando|
London|Paris|French Riviera|Rome|Venice|Florence|Athens|Greek Islands|Swiss Alps|
Vienna|Salzburg|Heidelberg|Amsterdam|Copenhagen|Stockholm|Madrid|Lisbon|Marrakesh|
Cairo|Kenya|Tokyo|Hong Kong|Bangkok|Sydney|New Zealand''',50)
    homes=items('''Miami Vice Pastel|Memphis Design|Art Deco Revival|Mauve Velvet|Teal Leather|
Black Lacquer|White Lacquer|Brass And Glass|Mirrored Wall|Lucite Living Room|
Rattan Sunroom|Wicker Conservatory|Palm Print Bedroom|Peach Bathroom|Avocado Kitchen|
Country Oak Kitchen|Rosewood Dining Room|Chrome Dining Room|Parsons Table|
Glass Block Den|Sunken Conversation Pit|Track Light Gallery|Neon Wet Bar|
Mauve Sectional|Chintz Sofa|Floral Wallpaper|Burgundy Leather|Wood Panel Den|
Deep Pile Carpet|Waterbed Bedroom|Canopy Bedroom|Brass Bed|Cedar Bedroom|
Oak Rolltop Office|Executive Leather Desk|Library Ladder|Porcelain Doll Display|
Ceramic Dalmatian Den|Elephant Table Lounge|Brass Duck Gallery|Gold Towel Bathroom|
Onyx Bath|Atlas Bookend Library|Milk Can Country Den|Art Deco Phone Room|
Tiffany Style Lighting|Stained Glass Foyer|Grandfather Clock Hall|Brass Fireplace|
Sunburst Mirror Hall''',50)
    outdoors=items('''West Wight Potter Sailboat|Sunfish Sailboat|Hobie Cat Catamaran|Snark Sailboat|
Windsurfer Rig|Laser Sailboat|Fishing Boat And Motor|Bass Boat And Trailer|Canoe Expedition|
Sea Kayak Fleet|Inflatable Boat Fleet|Kawasaki Jet Ski Pair|Water Ski Boat|
Pontoon Boat|Scuba Gear Fleet|Honda Gold Wing Tour|Honda Rebel Motorcycle Pair|
Yamaha Virago Tour|Suzuki Motorcycle Pair|Kawasaki Ninja Tour|Honda FourTrax Pair|
Yamaha ATV Trail Fleet|Snowmobile Pair|Pop-Up Camper|Travel Trailer|BMX Track|
Racing Bicycle Fleet|Mountain Bike Fleet|Roller Skate Rink|Nautilus Home Gym|
Universal Weight Gym|Racquetball Court|Backyard Basketball|Putting Green|
Golf Clubs And Cart|Tennis Court Gear|Riding Mower And Shed|Redwood Hot Tub|
Cedar Sauna|Above-Ground Pool|Patio Kitchen|Croquet Lawn|Shuffleboard Court|
Bumper Pool Lounge|Billiards Room|Table Tennis Club|Foosball Lounge|Dart League Den|
Bowling Practice Lane|Model Train Workshop''',50)
    sweets=items('''Jelly Beans|Gumballs|Saltwater Taffy|Peanut Brittle|Chocolate Coins|Red Licorice|
Black Licorice|Rock Candy|Chocolate Fudge|Marshmallow Peeps|Pop Rocks|Nerds|
Runts|Skittles|M&Ms|Reese\'s Pieces|Smarties|Sweet Tarts|Pixy Stix|Fun Dip|
Bottle Caps|Lemonheads|Red Hots|Atomic Fireballs|Candy Corn|Tootsie Rolls|
Dubble Bubble|Bazooka Gum|Big League Chew|Bubble Tape|Airheads|Ring Pops|Push Pops|
Lollipops|Gummy Bears|Gummy Worms|Sour Patch Kids|Swedish Fish|Jujubes|Gumdrops|
Peppermint Patties|Caramel Squares|Butterscotch Discs|Root Beer Barrels|
Candy Necklaces|Wax Bottles|Chocolate Raisins|Malted Milk Balls|Circus Peanuts|Pez Candy''',50)
    novelties=items("""NES With R.O.B. Game Room|NES Zapper Shooting Gallery|NES Power Pad Fitness Room|
Sega Master System Game Room|Sega Genesis Launch Room|TurboGrafx-16 Arcade Den|
Atari 7800 Games Lounge|Atari Lynx Road Trip Kit|Game Boy Family Travel Kit|
ColecoVision Family Game Room|Intellivision Sports Lounge|Vectrex Vector Game Room|
Power Glove Games Laboratory|Teddy Ruxpin Singing Bear Army|Cabbage Patch Kids Nursery|
Transformers Display Room|G.I. Joe Aircraft Carrier Fleet|Masters Of The Universe Castle|
Thundercats Cat's Lair Room|M.A.S.K. Boulder Hill Collection|Voltron Robot Hangar|
GoBots Command Center Collection|Care Bears Plush Mountain|My Little Pony Stable|
Rainbow Brite Color Castle|Garbage Pail Kids Card Vault|Micro Machines Miniature City|
Rubik's Cube Puzzle Emporium|Rubik's Snake Sculpture Gallery|Rubik's Magic Puzzle Wall|
Speak And Spell Learning Lab|Simon Electronic Game Lounge|Laser Tag Backyard Arena|
Photon Laser Combat Club|Pogo Ball Indoor Playground|Big Trak Robot Delivery Fleet|
Pound Puppies Adoption Palace|Popples Plush Party Room|California Raisins Dance Display|
ALF Living Room Makeover|E.T. Collectibles Phone-Home Room|Yamaha DX7 MIDI Studio|
Roland D-50 Synthesizer Studio|Roland TR-808 Rhythm Room|Roland TR-909 Drum Studio|
Korg M1 Music Workstation Suite|E-mu Emulator II Sampling Studio|Casio SK-1 Sampling Classroom|
Keytar And Spandex Stage Package|Giant Neon Roller Disco Party""",50)
    names=[]
    names += [f'{year} {car}' for car in cars for year in range(1985,1990)]
    # Each computer offering is a distinct complete package, not a claim that
    # one low-cost home computer retailed for several thousand dollars.
    names += [f'{computer} {bundle}' for computer in computers for bundle in
              ['10-UNIT CLASSROOM','BBS ROOM','GAMES AND PRINTER SUITE','HOME OFFICE SUITE','PROGRAMMING LAB']]
    names += [f'{game} {package}' for game in arcades for package in ['ARCADE CABINET','GAME ROOM']]
    names += [f'{device} {package}' for device in electronics for package in ['HOME THEATER','MEDIA ROOM']]
    names += [f'{place} {package}' for place in trips for package in ['FIRST CLASS TRIP','TWO-WEEK ESCAPE','FAMILY PACKAGE']]
    names += [f'{room} {package}' for room in homes for package in ['ROOM PACKAGE','DESIGNER SUITE']]
    names += [f'{gear} {package}' for gear in outdoors for package in ['ADVENTURE PACKAGE','SPORTS PACKAGE']]
    names += [f'{package} {sweet}' for sweet in sweets for package in ['1000 LBS OF','LIFETIME SUPPLY OF']]
    names += novelties
    assert len(names)==len(set(names))==1000
    assert all(0<len(name)<=48 and name.isascii() for name in names),[(name,len(name)) for name in names if len(name)>48]
    rng=random.Random(1987)
    rows=[(name,rng.randrange(1000,3001)*5) for name in names]
    rows[0]=(rows[0][0],5000);rows[-1]=(rows[-1][0],15000)
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise SystemExit('Refusing to overwrite an existing prize catalog; choose another output path.')
    with a.output.open('w',encoding='utf-8',newline='') as stream:
        writer=csv.writer(stream);writer.writerow(['PRIZE','VALUE']);writer.writerows(catalog())
    print('Wrote 1,000 distinct fictional 1980s-style prizes, $5,000-$15,000.')
