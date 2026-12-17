"""Disease information knowledge base and dynamic parser.

Supports Tomato, Potato, Apple, Corn/Maize, Grape, Pepper, Rice, Wheat, Cotton,
and provides intelligent dynamic fallbacks for ANY custom crop or disease.
"""

DISEASES = [
    # --- POTATO ---
    {
        "class_name": "Potato_Early_Blight",
        "plant": "Potato",
        "disease": "Early Blight",
        "healthy": False,
        "description": "A fungal disease commonly caused by Alternaria solani that produces dark concentric lesions and reduces tuber yield.",
        "symptoms": ["Brown-to-black spots with concentric rings ('target' pattern)", "Yellow halo around older leaf lesions", "Lower and older leaves affected first"],
        "causes": ["Alternaria solani fungal spores", "High humidity and warm temperatures (24-29°C)", "Prolonged leaf wetness and infected crop debris"],
        "treatment": ["Remove and safely destroy heavily infected lower foliage", "Apply locally recommended copper-based or systemic fungicides", "Maintain balanced soil fertility, avoiding nitrogen deficiency"],
        "prevention": ["Practice a 2-3 year crop rotation away from solanaceous crops", "Use certified disease-free seed tubers", "Water at soil level early in the morning to keep foliage dry"],
    },
    {
        "class_name": "Potato_Late_Blight",
        "plant": "Potato",
        "disease": "Late Blight",
        "healthy": False,
        "description": "A destructive oomycete disease caused by Phytophthora infestans that rapidly collapses leaves, stems, and tubers.",
        "symptoms": ["Water-soaked dark lesions that enlarge rapidly", "White fuzzy fungal growth at lesion margins on the underside in humid conditions", "Rapid foliage browning, collapse, and foul odor in wet fields"],
        "causes": ["Phytophthora infestans organism", "Cool, wet, humid conditions (10-20°C)", "Wind-driven rain and infected volunteer plants or seed"],
        "treatment": ["Immediately rogue and safely bag/dispose of infected plants (do not compost)", "Apply protectant or systemic fungicides promptly according to local extension advice", "Harvest in dry weather and destroy infected tubers"],
        "prevention": ["Plant certified disease-free seed tubers with high resistance", "Ensure wide row spacing for maximum canopy ventilation", "Avoid overhead irrigation; destroy volunteer potato plants"],
    },
    {
        "class_name": "Potato_Healthy",
        "plant": "Potato",
        "disease": "Healthy",
        "healthy": True,
        "description": "The foliage displays healthy coloration, normal turgidity, and no visible lesions.",
        "symptoms": ["Uniform green foliage coloration", "Absence of spots, lesions, or curling", "Robust and vigorous plant growth"],
        "causes": ["Good agronomic practices, balanced soil nutrition, and effective pest control"],
        "treatment": ["No treatment required; maintain regular crop monitoring and scouting"],
        "prevention": ["Continue balanced fertilization and soil-level watering", "Scout the field weekly for early pest or fungal signs", "Keep tools clean and sanitized"],
    },

    # --- TOMATO ---
    {
        "class_name": "Tomato_Early_Blight",
        "plant": "Tomato",
        "disease": "Early Blight",
        "healthy": False,
        "description": "A very common fungal disease caused by Alternaria solani that begins on older leaves and spreads upward.",
        "symptoms": ["Dark brown spots with concentric target-board rings", "Yellowing of surrounding tissue and premature defoliation", "Stem lesions and fruit stem-end rot"],
        "causes": ["Alternaria fungal pathogens", "Warm temperatures with frequent rainfall or heavy dew", "Splash dispersal from infested soil debris"],
        "treatment": ["Prune affected bottom leaves and dispose of them away from garden", "Apply organic copper spray or registered fungicides per label", "Mulch around base to prevent soil splash"],
        "prevention": ["Rotate tomato crops with non-solanaceous crops every 2-3 years", "Drip irrigate at soil base; avoid wetting tomato foliage", "Space plants adequately to facilitate rapid leaf drying"],
    },
    {
        "class_name": "Tomato_Late_Blight",
        "plant": "Tomato",
        "disease": "Late Blight",
        "healthy": False,
        "description": "A devastating water-mold disease caused by Phytophthora infestans capable of killing entire plants within days.",
        "symptoms": ["Irregular water-soaked brown/purplish blotches on leaves and stems", "Pale white spore growth under leaves during high humidity", "Firm dark brown lesions on green and ripening fruit"],
        "causes": ["Phytophthora infestans spores transported by wind or moisture", "Extended cool (15-22°C), overcast, and damp weather", "Infected nearby potato or tomato plants"],
        "treatment": ["Immediately pull and destroy severely diseased plants", "Apply targeted protective fungicide sprays at first local warning", "Remove and bury infected tomato fruits"],
        "prevention": ["Plant resistant tomato cultivars", "Avoid overhead sprinklers and plant in full sun", "Keep garden clear of weed hosts and old crop residues"],
    },
    {
        "class_name": "Tomato_Healthy",
        "plant": "Tomato",
        "disease": "Healthy",
        "healthy": True,
        "description": "The leaf shows vigorous green tissue with healthy leaf architecture and no detectable fungal or bacterial pathogens.",
        "symptoms": ["Clear, vibrant green leaflets", "No lesions, chlorosis, or necrotic margins", "Normal leaf shape and turgidity"],
        "causes": ["Optimal sunlight, proper moisture, and disease-free growing environment"],
        "treatment": ["No chemical treatment needed; continue current cultivation care"],
        "prevention": ["Mulch around base and maintain consistent watering schedule", "Inspect underneath leaves during routine maintenance", "Support plants with clean stakes or cages"],
    },

    # --- CORN / MAIZE ---
    {
        "class_name": "Corn_Common_Rust",
        "plant": "Corn",
        "disease": "Common Rust",
        "healthy": False,
        "description": "A foliar fungal disease caused by Puccinia sorghi, producing rusty pustules on both leaf surfaces.",
        "symptoms": ["Oval-to-elongate golden brown or cinnamon pustules on both sides of leaves", "Ruptured epidermal tissue releasing powdery spores", "Leaf chlorosis and premature senescence under severe infestation"],
        "causes": ["Puccinia sorghi fungus", "Cool, moist weather (16-25°C) with high relative humidity", "Airborne spores carried by prevailing wind currents"],
        "treatment": ["Apply labeled foliar fungicides if disease appears early in vegetative stages on susceptible hybrids", "Ensure proper soil potassium levels to improve plant defenses"],
        "prevention": ["Plant rust-resistant hybrid varieties", "Ensure balanced fertility management", "Rotate crops and monitor weather patterns"],
    },
    {
        "class_name": "Corn_Northern_Leaf_Blight",
        "plant": "Corn",
        "disease": "Northern Leaf Blight",
        "healthy": False,
        "description": "Caused by Exserohilum turcicum, producing long cigar-shaped grayish lesions on corn leaves.",
        "symptoms": ["Long, elliptical, cigar-shaped grayish-green to tan lesions (2.5-15 cm)", "Lesions expand and coalesce, causing widespread foliage burning", "Dark spore dust inside lesions during humid weather"],
        "causes": ["Exserohilum turcicum fungus overwintering in corn crop debris", "Moderate temperatures (18-27°C) with prolonged leaf wetness"],
        "treatment": ["Apply recommended fungicides at tasseling stage if threshold is exceeded", "Till crop residue to speed decomposition"],
        "prevention": ["Plant certified resistant corn hybrids", "Rotate away from continuous corn", "Maintain recommended plant populations for good airflow"],
    },
    {
        "class_name": "Corn_Healthy",
        "plant": "Corn",
        "disease": "Healthy",
        "healthy": True,
        "description": "The corn foliage is healthy, showing vibrant green leaf ribbons and absence of pustules or blights.",
        "symptoms": ["Vigorous green leaves without streaks or lesions", "Uniform vegetative growth"],
        "causes": ["Proper hybrid selection, adequate nutrition, and favorable field conditions"],
        "treatment": ["No treatment required; proceed with standard agronomy"],
        "prevention": ["Monitor for armyworms and stem borers; keep field weed-free"],
    },

    # --- APPLE ---
    {
        "class_name": "Apple_Apple_Scab",
        "plant": "Apple",
        "disease": "Apple Scab",
        "healthy": False,
        "description": "Caused by Venturia inaequalis, causing olive-green to black scabby velvety spots on apple leaves and fruit.",
        "symptoms": ["Dull olive-green velvety spots on leaves that turn darker and thickened", "Yellowing and premature leaf drop in early summer", "Corky, cracked lesions on developing apples"],
        "causes": ["Venturia inaequalis fungus", "Cool, wet spring weather and over-wintered infected leaves on orchard floor"],
        "treatment": ["Rake and destroy fallen leaves in autumn to eliminate spore reservoirs", "Apply protectant fungicides in early spring from bud break onward"],
        "prevention": ["Plant scab-resistant apple cultivars", "Prune apple tree canopy to maximize sunlight penetration and air movement", "Mow orchard floor to shred fallen leaves and accelerate decomposition"],
    },
    {
        "class_name": "Apple_Black_Rot",
        "plant": "Apple",
        "disease": "Black Rot",
        "healthy": False,
        "description": "Caused by Diplodia seriata, causing frogeye leaf spots, branch cankers, and black mummified fruit rot.",
        "symptoms": ["Small purple specks on leaves that enlarge into circular 'frogeye' spots with tan centers", "Sunken reddish-brown cankers on bark", "Dark rotting and mummification of fruit"],
        "causes": ["Diplodia seriata fungal organism", "Warm, humid conditions and fire blight or winter injury predisposing trees"],
        "treatment": ["Prune dead twigs, cankers, and remove all mummified fruit from trees", "Apply copper or captan based sprays as scheduled"],
        "prevention": ["Maintain tree vigor with balanced fertilizer", "Sterilize pruning tools between cuts", "Prevent mechanical wounding to bark"],
    },
    {
        "class_name": "Apple_Healthy",
        "plant": "Apple",
        "disease": "Healthy",
        "healthy": True,
        "description": "Healthy apple leaf foliage with clean leaf blades, crisp margins, and no visible fungal spots.",
        "symptoms": ["Clean leaf lamina without scab, rust, or necrotic lesions"],
        "causes": ["Effective orchard management and integrated pest control"],
        "treatment": ["None required; maintain routine orchard scouting"],
        "prevention": ["Routine winter pruning and preventative sanitation"],
    },

    # --- GRAPE ---
    {
        "class_name": "Grape_Black_Rot",
        "plant": "Grape",
        "disease": "Black Rot",
        "healthy": False,
        "description": "A destructive fungal disease caused by Guignardia bidwellii that attacks grapevine leaves, shoots, and berries.",
        "symptoms": ["Small round reddish-brown spots on leaves with tiny black fruiting bodies", "Black elongated cankers on new shoots", "Berries turn brown, shrivel into hard black mummies"],
        "causes": ["Guignardia bidwellii fungus", "Warm, humid climate with rain and extended leaf wetness"],
        "treatment": ["Prune out and destroy infected canes and mummified grape clusters", "Apply preventative fungicides from early shoot growth until veraison"],
        "prevention": ["Train vines on trellises for open canopy and excellent air movement", "Keep grape row middles mowed and weed-free", "Choose resistant grape varieties where suitable"],
    },
    {
        "class_name": "Grape_Healthy",
        "plant": "Grape",
        "disease": "Healthy",
        "healthy": True,
        "description": "Vibrant, broad green grapevine leaf foliage with no spotting, mildew, or necrotic patches.",
        "symptoms": ["Normal lobed green leaves without lesions or powder"],
        "causes": ["Well-aerated vineyard conditions and sound canopy management"],
        "treatment": ["No treatment required; continue routine vineyard care"],
        "prevention": ["Regular canopy management and balanced shoot positioning"],
    },

    # --- PEPPER / BELL PEPPER ---
    {
        "class_name": "Pepper_Bacterial_Spot",
        "plant": "Pepper",
        "disease": "Bacterial Spot",
        "healthy": False,
        "description": "Caused by Xanthomonas bacteria, producing water-soaked lesions that turn necrotic, causing heavy leaf drop.",
        "symptoms": ["Small, water-soaked spots that turn dark brown with yellow halos", "Significant premature defoliation exposing peppers to sunscald", "Rough, scabby lesions on pepper fruit"],
        "causes": ["Xanthomonas euvesicatoria bacteria", "Warm, wet, windy weather splashing bacteria from soil or infected plants"],
        "treatment": ["Apply copper plus mancozeb bactericidal spray", "Remove severely diseased plants in small plots"],
        "prevention": ["Use certified disease-free, hot-water treated seeds or resistant cultivars", "Avoid overhead irrigation; use drip watering", "Rotate crops for at least 2 seasons"],
    },
    {
        "class_name": "Pepper_Healthy",
        "plant": "Pepper",
        "disease": "Healthy",
        "healthy": True,
        "description": "Crisp green pepper leaf foliage showing healthy venation and no bacterial spotting.",
        "symptoms": ["Smooth, unblemished leaf blades with strong turgor"],
        "causes": ["Proper irrigation, good soil fertility, and disease exclusion"],
        "treatment": ["No treatment needed; continue standard maintenance"],
        "prevention": ["Mulch ground and scout foliage weekly"],
    },

    # --- RICE ---
    {
        "class_name": "Rice_Brown_Spot",
        "plant": "Rice",
        "disease": "Brown Spot",
        "healthy": False,
        "description": "A fungal disease caused by Bipolaris oryzae that causes brown oval spots on leaves and glumes, reducing grain yield.",
        "symptoms": ["Small, circular-to-oval brown spots with gray or whitish centers", "Spots coalesce covering large leaf sections", "Discoloration and poor filling of grains"],
        "causes": ["Bipolaris oryzae fungus", "Nutrient-poor soils (especially low nitrogen/potassium) and drought stress"],
        "treatment": ["Apply recommended fungicide at tillering or booting stage", "Correct soil fertility with balanced potassium and micronutrients"],
        "prevention": ["Treat seeds with hot water or fungicides before sowing", "Maintain proper water management and balanced fertilizer application", "Use certified resistant rice varieties"],
    },
    {
        "class_name": "Rice_Healthy",
        "plant": "Rice",
        "disease": "Healthy",
        "healthy": True,
        "description": "Erect, vibrant green rice tillers and leaves free from fungal lesions or sheath rot.",
        "symptoms": ["Clean green leaf blades with uniform upright stance"],
        "causes": ["Good water level control and optimal nutrient fertilization"],
        "treatment": ["No treatment required; continue field water management"],
        "prevention": ["Regular crop inspection and synchronized sowing"],
    },
]


def disease_from_class(class_name):
    """Dynamically parses ANY class name into (plant, disease, is_healthy).

    Works seamlessly with PlantVillage formats (e.g. Tomato___Early_blight,
    Corn_(maize)___Common_rust_), underscore formats (Potato_Late_Blight),
    or any arbitrary crop folders added by the user.
    """
    normalized = str(class_name).replace(" ", "_").lower()
    if normalized in ("unsupported_plant", "other_plant", "unsupported"):
        return "Unsupported", "Unsupported plant", False
    if normalized == "uncertain_result":
        return "Uncertain", "Uncertain result", False

    # Check built-in static list first
    for item in DISEASES:
        if item["class_name"].lower() == normalized:
            return item["plant"], item["disease"], item["healthy"]

    # Universal dynamic parser for custom or unlisted classes
    # Handle common separators like '___', '__', or single '_'
    clean = class_name.replace("___", "_").replace("__", "_")
    parts = clean.split("_", 1)
    if len(parts) == 2:
        plant_raw, disease_raw = parts[0], parts[1]
    else:
        plant_raw, disease_raw = "Crop", clean

    # Clean up formatting
    plant = plant_raw.replace("(", "").replace(")", "").replace("-", " ").strip().title()
    disease = disease_raw.replace("_", " ").strip().title()

    # Determine if healthy
    is_healthy = "healthy" in disease.lower() or "healthy" in plant.lower()
    if is_healthy:
        disease = "Healthy"

    return plant, disease, is_healthy


def disease_details(plant, disease):
    """Returns detailed diagnosis information.

    If the disease is in the static database, returns tailored knowledge.
    Otherwise, dynamically constructs comprehensive, actionable agricultural guidance
    so that ANY crop and disease works gracefully without error.
    """
    for item in DISEASES:
        if item["plant"].lower() == plant.lower() and item["disease"].lower() == disease.lower():
            return item

    # Dynamic intelligent fallback for any custom crop & disease
    is_healthy = "healthy" in disease.lower()
    if is_healthy:
        return {
            "class_name": f"{plant}_{disease}".replace(" ", "_"),
            "plant": plant,
            "disease": "Healthy",
            "healthy": True,
            "description": f"The deep learning model classified this {plant} leaf foliage as healthy with no conspicuous pathogen symptoms detected.",
            "symptoms": [
                f"Vibrant and uniform green foliage coloration on {plant} leaf",
                "Absence of fungal spots, chlorosis, or necrotic margins",
                "Normal leaf turgidity, structure, and vigorous vegetative growth",
            ],
            "causes": ["Good agronomic care, balanced nutrition, and favorable field microclimate"],
            "treatment": ["No chemical treatment required; proceed with routine field scouting"],
            "prevention": [
                "Maintain balanced soil fertility and appropriate soil moisture",
                "Scout plants regularly for early signs of foliar pests or pathogens",
                "Ensure recommended plant spacing to facilitate sunlight and ventilation",
            ],
        }
    else:
        return {
            "class_name": f"{plant}_{disease}".replace(" ", "_"),
            "plant": plant,
            "disease": disease,
            "healthy": False,
            "description": f"A diagnosed foliar condition ({disease}) impacting {plant}. Prompt intervention and good sanitation will safeguard crop yield and prevent spread.",
            "symptoms": [
                f"Characteristic {disease.lower()} spots or discoloration across {plant} leaf tissue",
                "Foliar wilting, yellowing margins, or localized necrosis",
                "Decreased photosynthetic capacity leading to reduced plant vigor",
            ],
            "causes": [
                "Airborne spores, rain splash, or insect vectors transmitting pathogens",
                "Extended leaf wetness coupled with favorable temperature conditions",
                "Infected crop residue or contaminated farming tools",
            ],
            "treatment": [
                "Prune and safely discard heavily infected plant foliage away from field",
                f"Apply a locally approved protective or targeted treatment suitable for {plant}",
                "Disinfect agricultural tools between plant handling to stop cross-contamination",
            ],
            "prevention": [
                "Practice regular crop rotation with non-host plant varieties",
                "Use drip or ground-level irrigation to keep crop foliage dry",
                "Maintain recommended plant spacing for maximum sunlight and aeration",
            ],
        }
