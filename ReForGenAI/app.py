# app.py
from flask import Flask, render_template, request

from modules import loc2img, locinfo, predict, img2plan

ReForGen = Flask(__name__) 
loc2img.activateauth()

# --- Define Routes ---
@ReForGen.route('/')  # Route for the homepage
def index():
    template_data= {
        'process':"Generate to see Results",
        'latitude': "",
        'longitude': "",
        'radius': "", 
        'temperature_celsius': "",
        'elevation_meters': "",
        'soil_ph': "",
        'soil_type_classes': "", 
        'climate_classes': ""   
    }
    return render_template('index.html', **template_data)

@ReForGen.route('/processing', methods=['POST'])  
def fetchinput():

    l1,l2=loc2img.getinput()
    loc2img.dwdimg(l1,l2)

    template_data = locinfo.get(l1,l2)
    
    # Ensure all fields have proper default values for template rendering
    if template_data.get('radius') is None:
        template_data['radius'] = ""
    if template_data.get('temperature_celsius') is None:
        template_data['temperature_celsius'] = None  # Keep as None for template check
    if template_data.get('elevation_meters') is None:
        template_data['elevation_meters'] = None
    if template_data.get('soil_ph') is None:
        template_data['soil_ph'] = None
    if template_data.get('soil_type_classes') is None:
        template_data['soil_type_classes'] = []
    if template_data.get('climate_classes') is None:
        template_data['climate_classes'] = []
    
    data=predict.format(template_data)
    
    trees=predict.trees(data,top_n=25)
    template_data['trees']=trees if trees else []  # Ensure trees is always a list
    
    # Only run img2plan if we have valid data
    try:
        img2plan.get()
    except Exception as e:
        print(f"Warning: Could not generate image plan: {e}")
    
    return render_template('index.html', **template_data)

# --- Run the Application ---
if __name__ == '__main__':
    ReForGen.run(debug=True, port=5001) 
