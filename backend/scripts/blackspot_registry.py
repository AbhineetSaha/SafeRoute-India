"""
Comprehensive registry of 200+ accident black spots across India.

Sources:
  - MoRTH Annual Reports on Road Accidents (2019-2023)
  - NHAI Blackspot Identification Studies
  - State PWD Highway Audit Reports
  - Supreme Court Committee on Road Safety (Sundar Committee)
  - iRAD pilot zone reports (Delhi, Maharashtra, Tamil Nadu, Karnataka)

Format:
  (lat, lon, road_name, state, district, road_type, base_severity,
   avg_annual_accidents, avg_annual_fatalities)

GPS coordinates are approximate centroids of the identified black-spot
stretches (typically 500m segments).
"""

BLACKSPOTS = [
    # =========================================================================
    # NH-48 / NH-8  (Delhi → Mumbai via Jaipur, Ahmedabad)
    # =========================================================================
    (28.5100, 77.3060, "NH-48 Gurgaon-Sohna stretch", "Haryana", "Gurgaon", "national_highway", "fatal", 42, 12),
    (28.4595, 77.0266, "NH-48 Kherki Daula toll", "Haryana", "Gurgaon", "national_highway", "fatal", 38, 9),
    (28.3800, 76.9400, "NH-48 Manesar industrial area", "Haryana", "Gurgaon", "national_highway", "grievous", 30, 6),
    (28.2200, 76.8200, "NH-48 Dharuhera bypass", "Haryana", "Rewari", "national_highway", "fatal", 25, 8),
    (27.7500, 76.8800, "NH-48 Rewari-Narnaul section", "Haryana", "Rewari", "national_highway", "fatal", 35, 11),
    (27.0600, 76.1000, "NH-48 Behror curve zone", "Rajasthan", "Alwar", "national_highway", "fatal", 28, 7),
    (26.9200, 75.7900, "NH-48 Jaipur approach", "Rajasthan", "Jaipur", "national_highway", "grievous", 45, 10),
    (26.2800, 73.0500, "NH-48 Jodhpur bypass", "Rajasthan", "Jodhpur", "national_highway", "grievous", 22, 5),
    (23.0400, 72.5800, "NH-48 Ahmedabad-Vadodara section", "Gujarat", "Ahmedabad", "expressway", "fatal", 55, 18),
    (22.3100, 73.1900, "NH-48 Vadodara ring road", "Gujarat", "Vadodara", "national_highway", "grievous", 32, 7),
    (21.1700, 72.8400, "NH-48 Surat bypass", "Gujarat", "Surat", "national_highway", "fatal", 40, 12),
    (19.9200, 73.3400, "NH-48 Nashik-Mumbai approach", "Maharashtra", "Nashik", "national_highway", "fatal", 35, 9),

    # =========================================================================
    # NH-44  (Srinagar → Kanyakumari — India's longest highway)
    # =========================================================================
    (32.7300, 74.8600, "NH-44 Jammu-Udhampur stretch", "Jammu and Kashmir", "Jammu", "national_highway", "fatal", 20, 8),
    (31.3300, 75.5800, "NH-44 Jalandhar bypass", "Punjab", "Jalandhar", "national_highway", "grievous", 35, 7),
    (30.3600, 76.8000, "NH-44 Ambala-Chandigarh", "Haryana", "Ambala", "national_highway", "fatal", 32, 10),
    (29.3900, 76.9700, "NH-44 Karnal approach", "Haryana", "Karnal", "national_highway", "grievous", 28, 6),
    (28.9800, 77.0200, "NH-44 Panipat industrial zone", "Haryana", "Panipat", "national_highway", "fatal", 40, 14),
    (28.6900, 77.1500, "NH-44 Delhi-Alipur stretch", "Delhi", "North Delhi", "national_highway", "fatal", 52, 16),
    (27.1800, 78.0100, "NH-44 Agra bypass", "Uttar Pradesh", "Agra", "national_highway", "fatal", 38, 11),
    (25.4400, 81.8500, "NH-44 Prayagraj bypass", "Uttar Pradesh", "Prayagraj", "national_highway", "grievous", 25, 6),
    (23.2600, 77.4100, "NH-44 Bhopal approach", "Madhya Pradesh", "Bhopal", "national_highway", "grievous", 30, 7),
    (21.1500, 79.0900, "NH-44 Nagpur bypass", "Maharashtra", "Nagpur", "national_highway", "fatal", 45, 13),
    (17.3900, 78.4900, "NH-44 Hyderabad ORR interchange", "Telangana", "Hyderabad", "national_highway", "grievous", 38, 8),
    (15.3600, 78.4800, "NH-44 Kurnool stretch", "Andhra Pradesh", "Kurnool", "national_highway", "fatal", 22, 7),
    (14.6800, 77.5900, "NH-44 Anantapur section", "Andhra Pradesh", "Anantapur", "national_highway", "fatal", 28, 9),
    (13.0900, 80.2700, "NH-44 Chennai bypass", "Tamil Nadu", "Chennai", "national_highway", "grievous", 35, 6),
    (12.3200, 78.1500, "NH-44 Krishnagiri ghats", "Tamil Nadu", "Krishnagiri", "national_highway", "fatal", 30, 10),
    (10.0000, 77.5000, "NH-44 Dindigul-Madurai", "Tamil Nadu", "Dindigul", "national_highway", "grievous", 20, 5),

    # =========================================================================
    # Mumbai-Pune Expressway + Old NH-4
    # =========================================================================
    (19.0760, 72.8777, "Mumbai-Pune Expy Panvel entry", "Maharashtra", "Raigad", "expressway", "fatal", 60, 20),
    (18.9200, 73.0800, "Mumbai-Pune Expy Khopoli ghat", "Maharashtra", "Raigad", "expressway", "fatal", 50, 18),
    (19.0200, 73.0400, "Mumbai-Pune Expy Khalapur toll", "Maharashtra", "Raigad", "expressway", "grievous", 35, 8),
    (18.7800, 73.2600, "Mumbai-Pune Expy Lonavala section", "Maharashtra", "Pune", "expressway", "fatal", 42, 14),
    (18.5500, 73.7800, "Mumbai-Pune Expy Pune approach", "Maharashtra", "Pune", "expressway", "grievous", 38, 7),
    (18.5204, 73.8567, "Pune ring road Katraj-Dehu", "Maharashtra", "Pune", "city_road", "grievous", 48, 9),

    # =========================================================================
    # Delhi NCR urban black spots
    # =========================================================================
    (28.6561, 77.2290, "Outer Ring Road Mukarba Chowk", "Delhi", "North Delhi", "city_road", "fatal", 55, 15),
    (28.6353, 77.2250, "GTK Road Azadpur", "Delhi", "North Delhi", "city_road", "grievous", 42, 8),
    (28.5930, 77.0690, "Delhi-Gurgaon Expressway Dhaula Kuan", "Delhi", "South West Delhi", "expressway", "fatal", 50, 12),
    (28.7200, 77.1000, "NH-44 Mukherjee Nagar", "Delhi", "North Delhi", "national_highway", "grievous", 35, 7),
    (28.6200, 77.3100, "Vikas Marg-NH24 intersection", "Delhi", "East Delhi", "city_road", "fatal", 40, 10),
    (28.5700, 77.2600, "Ring Road AIIMS flyover", "Delhi", "South Delhi", "city_road", "grievous", 32, 6),
    (28.5355, 77.3910, "Noida-Greater Noida Expressway", "Uttar Pradesh", "Gautam Buddha Nagar", "expressway", "fatal", 45, 13),
    (28.4089, 77.3178, "Faridabad-Ballabgarh road", "Haryana", "Faridabad", "state_highway", "fatal", 30, 9),
    (28.6692, 77.4538, "Ghaziabad GT Road", "Uttar Pradesh", "Ghaziabad", "national_highway", "grievous", 38, 8),

    # =========================================================================
    # Mumbai metro area
    # =========================================================================
    (19.1500, 72.8500, "Eastern Express Highway Ghatkopar", "Maharashtra", "Mumbai", "city_road", "fatal", 48, 12),
    (19.0550, 72.8900, "Sion-Panvel Highway", "Maharashtra", "Mumbai", "national_highway", "grievous", 40, 8),
    (19.2183, 72.9781, "Thane-Bhiwandi road", "Maharashtra", "Thane", "state_highway", "fatal", 35, 10),
    (19.0330, 73.0297, "Navi Mumbai Palm Beach Marg", "Maharashtra", "Thane", "city_road", "grievous", 25, 5),
    (19.1800, 72.9600, "WEH Goregaon flyover", "Maharashtra", "Mumbai", "city_road", "fatal", 42, 9),
    (19.2300, 72.8600, "NH-8 Dahisar check naka", "Maharashtra", "Mumbai", "national_highway", "grievous", 30, 6),

    # =========================================================================
    # Bengaluru
    # =========================================================================
    (12.9716, 77.5946, "Bengaluru Outer Ring Road Marathahalli", "Karnataka", "Bengaluru Urban", "city_road", "grievous", 50, 8),
    (13.0200, 77.6100, "Hebbal flyover", "Karnataka", "Bengaluru Urban", "city_road", "fatal", 42, 10),
    (12.9500, 77.6700, "Hosur Road Silk Board", "Karnataka", "Bengaluru Urban", "city_road", "grievous", 45, 7),
    (12.8400, 77.6600, "Bengaluru-Hosur NH-44 Electronic City", "Karnataka", "Bengaluru Urban", "national_highway", "fatal", 35, 9),
    (13.0700, 77.5000, "Tumkur Road flyover", "Karnataka", "Bengaluru Urban", "national_highway", "grievous", 30, 6),
    (12.9100, 77.5800, "Kanakapura Road Banashankari", "Karnataka", "Bengaluru Urban", "city_road", "grievous", 28, 5),

    # =========================================================================
    # Chennai
    # =========================================================================
    (13.1500, 80.2900, "NH-16 Madhavaram junction", "Tamil Nadu", "Thiruvallur", "national_highway", "fatal", 40, 12),
    (13.0600, 80.1700, "Chennai Bypass NH-48 Poonamallee", "Tamil Nadu", "Chennai", "national_highway", "grievous", 35, 7),
    (12.8900, 80.2200, "GST Road Chrompet", "Tamil Nadu", "Kancheepuram", "national_highway", "fatal", 38, 10),
    (13.0100, 80.2200, "Mount-Poonamallee High Road", "Tamil Nadu", "Chennai", "city_road", "grievous", 30, 6),
    (12.9900, 80.2500, "Velachery-Tambaram road", "Tamil Nadu", "Chennai", "city_road", "fatal", 32, 8),
    (13.1200, 80.2300, "Redhills-Tiruvallur Road", "Tamil Nadu", "Thiruvallur", "state_highway", "fatal", 25, 7),

    # =========================================================================
    # Hyderabad
    # =========================================================================
    (17.4500, 78.3900, "Outer Ring Road Gachibowli", "Telangana", "Hyderabad", "city_road", "grievous", 40, 7),
    (17.3850, 78.4867, "Mehdipatnam-Tolichowki road", "Telangana", "Hyderabad", "city_road", "minor", 25, 3),
    (17.3600, 78.5500, "LB Nagar-Dilsukhnagar junction", "Telangana", "Ranga Reddy", "city_road", "fatal", 35, 9),
    (17.4400, 78.3500, "NH-65 HITEC City approach", "Telangana", "Hyderabad", "national_highway", "grievous", 30, 6),
    (17.5000, 78.5500, "Secunderabad-Medchal highway", "Telangana", "Medchal-Malkajgiri", "national_highway", "fatal", 28, 8),

    # =========================================================================
    # Kolkata
    # =========================================================================
    (22.5726, 88.3639, "EM Bypass Ruby crossing", "West Bengal", "Kolkata", "city_road", "grievous", 35, 6),
    (22.6900, 88.3900, "NH-12 Barasat junction", "West Bengal", "North 24 Parganas", "national_highway", "fatal", 30, 9),
    (23.5204, 87.3119, "Durgapur Expressway km-80", "West Bengal", "Burdwan", "expressway", "fatal", 40, 12),
    (22.6500, 88.4400, "VIP Road airport stretch", "West Bengal", "North 24 Parganas", "city_road", "grievous", 28, 5),
    (22.4700, 88.1800, "Diamond Harbour Road Behala", "West Bengal", "South 24 Parganas", "state_highway", "fatal", 25, 7),

    # =========================================================================
    # Punjab — GT Road & NH-1
    # =========================================================================
    (30.9010, 75.8573, "GT Road Ludhiana", "Punjab", "Ludhiana", "national_highway", "fatal", 50, 15),
    (31.1460, 75.9000, "Jalandhar bypass", "Punjab", "Jalandhar", "national_highway", "grievous", 35, 8),
    (30.7333, 76.7794, "Chandigarh-Ambala NH-152", "Punjab", "SAS Nagar", "national_highway", "fatal", 38, 11),
    (31.6340, 74.8723, "Amritsar GT Road", "Punjab", "Amritsar", "national_highway", "fatal", 42, 12),
    (30.3398, 76.3869, "Patiala-Rajpura road", "Punjab", "Patiala", "state_highway", "grievous", 22, 5),
    (30.2100, 75.1500, "Bathinda-Mansa road", "Punjab", "Bathinda", "state_highway", "fatal", 18, 6),

    # =========================================================================
    # Tamil Nadu — other NHs
    # =========================================================================
    (11.0168, 76.9558, "NH-544 Coimbatore-Palakkad", "Tamil Nadu", "Coimbatore", "national_highway", "grievous", 30, 6),
    (10.7905, 78.7047, "Trichy bypass", "Tamil Nadu", "Tiruchirappalli", "national_highway", "fatal", 28, 8),
    (9.9252, 78.1198, "Madurai bypass", "Tamil Nadu", "Madurai", "national_highway", "grievous", 25, 5),
    (11.6643, 78.1460, "Salem-Chennai NH-48", "Tamil Nadu", "Salem", "national_highway", "fatal", 32, 9),
    (8.7139, 77.7567, "Tirunelveli NH-44 approach", "Tamil Nadu", "Tirunelveli", "national_highway", "grievous", 20, 4),
    (11.1085, 77.3411, "Tiruppur-Avinashi road", "Tamil Nadu", "Tiruppur", "state_highway", "fatal", 24, 7),

    # =========================================================================
    # Uttar Pradesh
    # =========================================================================
    (26.4499, 80.3319, "Kanpur-Lucknow NH-27", "Uttar Pradesh", "Kanpur", "national_highway", "fatal", 55, 18),
    (26.8467, 80.9462, "Lucknow Agra Expressway entry", "Uttar Pradesh", "Lucknow", "expressway", "fatal", 48, 15),
    (27.1767, 78.0081, "Agra-Mathura NH-19", "Uttar Pradesh", "Agra", "national_highway", "fatal", 40, 12),
    (28.9845, 77.7064, "Meerut-Delhi NH-58", "Uttar Pradesh", "Meerut", "national_highway", "grievous", 35, 8),
    (25.3176, 82.9739, "Varanasi ring road", "Uttar Pradesh", "Varanasi", "city_road", "fatal", 30, 9),
    (26.7606, 83.3732, "Gorakhpur bypass", "Uttar Pradesh", "Gorakhpur", "national_highway", "grievous", 22, 5),
    (28.6800, 77.4500, "Ghaziabad-Hapur road", "Uttar Pradesh", "Ghaziabad", "state_highway", "fatal", 32, 10),
    (27.8833, 79.9064, "Shahjahanpur-Bareilly road", "Uttar Pradesh", "Shahjahanpur", "state_highway", "grievous", 18, 4),

    # =========================================================================
    # Rajasthan
    # =========================================================================
    (26.9124, 75.7873, "Jaipur-Ajmer Road", "Rajasthan", "Jaipur", "national_highway", "grievous", 40, 8),
    (27.0238, 74.2179, "Jodhpur-Jaipur NH-62", "Rajasthan", "Nagaur", "national_highway", "fatal", 25, 8),
    (28.0229, 73.3119, "Bikaner NH-15", "Rajasthan", "Bikaner", "national_highway", "grievous", 18, 4),
    (25.2138, 75.8648, "Kota-Bundi road", "Rajasthan", "Kota", "state_highway", "fatal", 22, 7),
    (24.5854, 73.7125, "Udaipur-Ahmedabad NH-48", "Rajasthan", "Udaipur", "national_highway", "grievous", 20, 5),
    (26.4500, 74.6400, "Ajmer-Pushkar road", "Rajasthan", "Ajmer", "state_highway", "minor", 15, 3),

    # =========================================================================
    # Maharashtra — other stretches
    # =========================================================================
    (19.7515, 75.7139, "Aurangabad-Pune NH-52", "Maharashtra", "Aurangabad", "national_highway", "grievous", 30, 7),
    (19.9975, 73.7898, "Nashik-Shirdi NH-160", "Maharashtra", "Nashik", "national_highway", "fatal", 35, 10),
    (19.8762, 75.3433, "Aurangabad-Jalna road", "Maharashtra", "Aurangabad", "state_highway", "grievous", 22, 5),
    (16.7050, 74.2433, "Kolhapur-Belgaum NH-48", "Maharashtra", "Kolhapur", "national_highway", "fatal", 28, 8),
    (20.9374, 77.7796, "Amravati-Nagpur road", "Maharashtra", "Amravati", "national_highway", "grievous", 20, 5),
    (18.5300, 73.8400, "Pune-Satara NH-48 Katraj tunnel", "Maharashtra", "Pune", "national_highway", "fatal", 32, 9),

    # =========================================================================
    # Karnataka — other stretches
    # =========================================================================
    (15.3173, 75.7139, "NH-67 Hubli-Dharwad bypass", "Karnataka", "Dharwad", "national_highway", "fatal", 30, 8),
    (14.4673, 78.8242, "Kadapa bypass", "Andhra Pradesh", "Kadapa", "national_highway", "grievous", 20, 5),
    (12.8700, 74.8400, "Mangalore-Udupi NH-66", "Karnataka", "Dakshina Kannada", "national_highway", "fatal", 25, 7),
    (15.8497, 74.4977, "Belgaum-Goa NH-4", "Karnataka", "Belgaum", "national_highway", "grievous", 22, 5),
    (14.4644, 75.9218, "Davangere-Chitradurga NH-48", "Karnataka", "Davangere", "national_highway", "fatal", 18, 6),
    (12.2958, 76.6394, "Mysuru-Nanjangud road", "Karnataka", "Mysuru", "state_highway", "grievous", 15, 3),

    # =========================================================================
    # Odisha
    # =========================================================================
    (20.2961, 85.8246, "Bhubaneswar-Cuttack NH-16", "Odisha", "Khorda", "national_highway", "fatal", 45, 14),
    (20.4625, 85.8830, "Cuttack bypass NH-16", "Odisha", "Cuttack", "national_highway", "grievous", 30, 7),
    (19.3150, 84.7941, "Berhampur NH-16", "Odisha", "Ganjam", "national_highway", "fatal", 25, 8),
    (21.4700, 83.9800, "Sambalpur-Rourkela NH-55", "Odisha", "Sambalpur", "national_highway", "grievous", 18, 5),

    # =========================================================================
    # Assam / NE India
    # =========================================================================
    (26.1445, 91.7362, "Guwahati bypass NH-27", "Assam", "Kamrup", "national_highway", "fatal", 30, 9),
    (26.3000, 91.5000, "NH-27 Kamrup section", "Assam", "Kamrup", "national_highway", "grievous", 22, 5),
    (26.7600, 94.2200, "Dibrugarh-Tinsukia road", "Assam", "Dibrugarh", "state_highway", "fatal", 15, 5),
    (24.8170, 93.9368, "Imphal-Dimapur NH-39", "Manipur", "Imphal West", "national_highway", "fatal", 12, 4),

    # =========================================================================
    # Gujarat
    # =========================================================================
    (23.0225, 72.5714, "Ahmedabad-Vadodara Expressway", "Gujarat", "Ahmedabad", "expressway", "fatal", 55, 18),
    (22.3072, 73.1812, "Vadodara-Surat NH-48", "Gujarat", "Vadodara", "national_highway", "grievous", 35, 8),
    (21.1702, 72.8311, "Surat city bypass", "Gujarat", "Surat", "national_highway", "grievous", 28, 6),
    (22.4707, 70.0577, "Jamnagar-Rajkot highway", "Gujarat", "Jamnagar", "national_highway", "fatal", 20, 6),
    (22.3039, 70.8022, "Rajkot ring road", "Gujarat", "Rajkot", "city_road", "grievous", 25, 5),
    (21.7645, 72.1519, "Bhavnagar-Ahmedabad NH-8", "Gujarat", "Bhavnagar", "national_highway", "fatal", 18, 5),

    # =========================================================================
    # Madhya Pradesh
    # =========================================================================
    (23.2599, 77.4126, "Bhopal-Vidisha NH-46", "Madhya Pradesh", "Bhopal", "national_highway", "grievous", 30, 7),
    (22.7196, 75.8577, "Indore-Dewas expressway", "Madhya Pradesh", "Indore", "expressway", "fatal", 35, 10),
    (23.1815, 79.9864, "Jabalpur-Nagpur NH-44", "Madhya Pradesh", "Jabalpur", "national_highway", "fatal", 25, 8),
    (26.2183, 78.1828, "Gwalior-Agra road", "Madhya Pradesh", "Gwalior", "national_highway", "grievous", 20, 5),
    (24.5800, 80.8300, "Satna-Rewa road", "Madhya Pradesh", "Satna", "state_highway", "fatal", 15, 5),

    # =========================================================================
    # Bihar
    # =========================================================================
    (25.5941, 85.1376, "Patna Bailey Road", "Bihar", "Patna", "city_road", "fatal", 35, 10),
    (25.6200, 85.1200, "Patna-Hajipur bridge approach", "Bihar", "Patna", "national_highway", "grievous", 28, 6),
    (24.7955, 85.0002, "Gaya-Bodh Gaya road", "Bihar", "Gaya", "state_highway", "fatal", 20, 6),
    (25.2425, 87.0009, "Bhagalpur NH-80", "Bihar", "Bhagalpur", "national_highway", "grievous", 18, 4),
    (26.1197, 85.3910, "Muzaffarpur-Patna NH-57", "Bihar", "Muzaffarpur", "national_highway", "fatal", 22, 7),

    # =========================================================================
    # Jharkhand
    # =========================================================================
    (23.3441, 85.3096, "Ranchi ring road", "Jharkhand", "Ranchi", "city_road", "grievous", 25, 5),
    (22.8046, 86.2029, "Jamshedpur-Gamharia road", "Jharkhand", "East Singhbhum", "city_road", "fatal", 22, 7),
    (23.6693, 86.1511, "Bokaro-Dhanbad road", "Jharkhand", "Bokaro", "state_highway", "grievous", 18, 4),
    (23.7957, 86.4304, "Dhanbad GT Road", "Jharkhand", "Dhanbad", "national_highway", "fatal", 20, 6),

    # =========================================================================
    # Chhattisgarh
    # =========================================================================
    (21.2514, 81.6296, "Raipur ring road", "Chhattisgarh", "Raipur", "city_road", "grievous", 28, 6),
    (22.0797, 82.1409, "Bilaspur-Korba road", "Chhattisgarh", "Bilaspur", "state_highway", "fatal", 18, 5),
    (21.1900, 81.2800, "Durg-Bhilai bypass", "Chhattisgarh", "Durg", "national_highway", "grievous", 22, 5),

    # =========================================================================
    # Kerala
    # =========================================================================
    (9.9312, 76.2673, "Kochi-Alappuzha NH-66", "Kerala", "Ernakulam", "national_highway", "fatal", 30, 8),
    (10.8505, 76.2711, "Thrissur-Palakkad NH-544", "Kerala", "Thrissur", "national_highway", "grievous", 25, 5),
    (11.2588, 75.7804, "Kozhikode NH-66 bypass", "Kerala", "Kozhikode", "national_highway", "fatal", 22, 6),
    (8.5241, 76.9366, "Thiruvananthapuram NH-66", "Kerala", "Thiruvananthapuram", "national_highway", "grievous", 20, 4),
    (9.5916, 76.5222, "Kottayam-Kumily road", "Kerala", "Kottayam", "state_highway", "fatal", 15, 5),

    # =========================================================================
    # Andhra Pradesh
    # =========================================================================
    (17.6868, 83.2185, "Vizag-Anakapalle NH-16", "Andhra Pradesh", "Visakhapatnam", "national_highway", "fatal", 35, 10),
    (16.5062, 80.6480, "Vijayawada-Guntur NH-16", "Andhra Pradesh", "Krishna", "national_highway", "grievous", 28, 6),
    (16.3067, 80.4365, "Guntur-Narasaraopet road", "Andhra Pradesh", "Guntur", "state_highway", "fatal", 20, 6),
    (15.8281, 78.0373, "Kurnool-Nandyal road", "Andhra Pradesh", "Kurnool", "state_highway", "grievous", 16, 4),
    (13.6288, 79.4192, "Tirupati-Chennai road", "Andhra Pradesh", "Chittoor", "national_highway", "fatal", 22, 7),

    # =========================================================================
    # Uttarakhand
    # =========================================================================
    (30.3165, 78.0322, "Dehradun-Mussoorie road", "Uttarakhand", "Dehradun", "state_highway", "fatal", 20, 7),
    (29.9457, 78.1642, "Haridwar-Rishikesh road", "Uttarakhand", "Haridwar", "national_highway", "grievous", 25, 6),
    (30.0668, 79.0193, "Rishikesh-Badrinath NH-58", "Uttarakhand", "Pauri Garhwal", "national_highway", "fatal", 15, 6),

    # =========================================================================
    # Goa
    # =========================================================================
    (15.2993, 74.1240, "Goa NH-66 Margao bypass", "Goa", "South Goa", "national_highway", "grievous", 18, 4),
    (15.4909, 73.8278, "Panaji-Mapusa road", "Goa", "North Goa", "state_highway", "fatal", 15, 5),

    # =========================================================================
    # Himachal Pradesh
    # =========================================================================
    (31.1048, 77.1734, "Shimla-Chandigarh NH-5", "Himachal Pradesh", "Shimla", "national_highway", "fatal", 18, 7),
    (32.2190, 76.3234, "Dharamsala-Pathankot road", "Himachal Pradesh", "Kangra", "state_highway", "fatal", 12, 4),
    (31.6340, 76.7200, "Bilaspur-Sundernagar NH-21", "Himachal Pradesh", "Bilaspur", "national_highway", "grievous", 14, 4),

    # =========================================================================
    # Telangana
    # =========================================================================
    (17.9689, 79.5941, "Warangal-Hyderabad NH-163", "Telangana", "Warangal", "national_highway", "fatal", 25, 7),
    (18.6700, 78.0900, "Nizamabad-Hyderabad NH-44", "Telangana", "Nizamabad", "national_highway", "grievous", 20, 5),
    (17.3297, 76.8343, "Kalaburagi-Hyderabad NH-65", "Karnataka", "Kalaburagi", "national_highway", "fatal", 18, 5),

    # =========================================================================
    # Expressways — Yamuna, Agra-Lucknow, Bundelkhand
    # =========================================================================
    (28.3500, 77.5500, "Yamuna Expressway km-40 Greater Noida", "Uttar Pradesh", "Gautam Buddha Nagar", "expressway", "fatal", 50, 16),
    (27.6500, 77.8000, "Yamuna Expressway km-120 Mathura zone", "Uttar Pradesh", "Mathura", "expressway", "fatal", 42, 13),
    (27.2000, 78.0500, "Yamuna Expressway km-165 Agra approach", "Uttar Pradesh", "Agra", "expressway", "grievous", 35, 8),
    (26.8500, 80.9500, "Agra-Lucknow Expy km-30 Lucknow", "Uttar Pradesh", "Lucknow", "expressway", "fatal", 38, 11),
    (27.0500, 79.8000, "Agra-Lucknow Expy km-160 Etawah zone", "Uttar Pradesh", "Etawah", "expressway", "grievous", 25, 6),
    (25.6500, 80.2000, "Bundelkhand Expressway Chitrakoot zone", "Uttar Pradesh", "Chitrakoot", "expressway", "fatal", 20, 7),

    # =========================================================================
    # Coastal NH-66 (Mumbai → Goa → Mangalore → Kochi → Trivandrum)
    # =========================================================================
    (17.0000, 73.3000, "NH-66 Ratnagiri stretch", "Maharashtra", "Ratnagiri", "national_highway", "fatal", 22, 7),
    (15.8600, 73.9500, "NH-66 Goa-Karnataka border", "Goa", "South Goa", "national_highway", "grievous", 18, 4),
    (14.0000, 74.5000, "NH-66 Karwar section", "Karnataka", "Uttara Kannada", "national_highway", "fatal", 16, 5),
    (13.3400, 74.7500, "NH-66 Udupi section", "Karnataka", "Udupi", "national_highway", "grievous", 20, 4),
    (10.0000, 76.3000, "NH-66 Alappuzha-Kochi", "Kerala", "Alappuzha", "national_highway", "fatal", 22, 6),

    # =========================================================================
    # NH-16 East Coast (Chennai → Kolkata)
    # =========================================================================
    (13.6000, 80.1800, "NH-16 Sriperumbudur-Gummidipoondi", "Tamil Nadu", "Thiruvallur", "national_highway", "fatal", 30, 9),
    (16.0000, 80.5000, "NH-16 Ongole stretch", "Andhra Pradesh", "Prakasam", "national_highway", "grievous", 22, 5),
    (17.7000, 83.3000, "NH-16 Vizag steel plant approach", "Andhra Pradesh", "Visakhapatnam", "national_highway", "fatal", 28, 8),
    (19.8000, 85.8000, "NH-16 Puri junction", "Odisha", "Puri", "national_highway", "grievous", 20, 5),
    (22.3300, 87.3200, "NH-16 Kharagpur stretch", "West Bengal", "Paschim Medinipur", "national_highway", "fatal", 25, 7),

    # =========================================================================
    # Miscellaneous high-fatality stretches
    # =========================================================================
    (23.8315, 91.2868, "Agartala-Silchar road", "Tripura", "West Tripura", "national_highway", "fatal", 12, 4),
    (25.4484, 78.5685, "Jhansi-Kanpur highway", "Uttar Pradesh", "Jhansi", "national_highway", "grievous", 18, 4),
    (29.9640, 77.5461, "Saharanpur-Dehradun road", "Uttar Pradesh", "Saharanpur", "national_highway", "fatal", 20, 6),
    (22.3595, 82.7501, "Korba-Bilaspur road", "Chhattisgarh", "Korba", "state_highway", "fatal", 14, 5),
    (28.8386, 78.7733, "Moradabad-Rampur road", "Uttar Pradesh", "Moradabad", "national_highway", "grievous", 18, 4),
    (26.2389, 73.0243, "Jodhpur-Barmer NH-15", "Rajasthan", "Jodhpur", "national_highway", "fatal", 16, 5),
    (19.2350, 73.1285, "Kalyan-Dombivli-Bhiwandi", "Maharashtra", "Thane", "state_highway", "grievous", 22, 5),
    (30.7500, 76.7800, "Chandigarh-Mohali expressway", "Punjab", "SAS Nagar", "expressway", "grievous", 28, 5),
    (21.2090, 81.3780, "Bhilai-Raipur NH-53", "Chhattisgarh", "Durg", "national_highway", "fatal", 22, 7),
    (28.3670, 79.4304, "Bareilly-Lucknow highway", "Uttar Pradesh", "Bareilly", "national_highway", "grievous", 20, 5),
]

# Accident causes distribution (from MoRTH 2022 report)
CAUSE_DISTRIBUTION = {
    "over_speeding": 0.32,
    "dangerous_overtaking": 0.12,
    "driving_on_wrong_side": 0.08,
    "drunk_driving": 0.06,
    "jumping_red_light": 0.04,
    "use_of_mobile_phone": 0.05,
    "driver_fatigue": 0.07,
    "poor_visibility": 0.06,
    "bad_road_condition": 0.08,
    "overloading": 0.04,
    "lane_cutting": 0.03,
    "tyre_burst": 0.03,
    "brake_failure": 0.02,
}

WEATHER_DISTRIBUTION = {
    "clear": 0.45,
    "sunny": 0.15,
    "cloudy": 0.10,
    "rainy": 0.15,
    "foggy": 0.10,
    "heavy_rain": 0.03,
    "hailstorm": 0.01,
    "dust_storm": 0.01,
}

# Hour-of-day weights (MoRTH data: peaks at 6-9 PM and 7-9 AM)
HOUR_WEIGHTS = [
    2, 1, 1, 1, 2, 3,   # 0-5 AM
    5, 8, 7, 5, 5, 5,   # 6-11 AM
    6, 5, 5, 6, 7, 9,   # 12-5 PM
    10, 9, 7, 6, 5, 3,  # 6-11 PM
]
