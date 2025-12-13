# modules/loc2img.py
from flask import Flask, render_template, request, redirect, url_for
import ee
import requests  # Library to make HTTP requests
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv() 

def activateauth():
   # Get project ID and URL from environment variables
   project_id = os.getenv('EARTH_ENGINE_PROJECT_ID')
   high_volume_url = os.getenv('EARTH_ENGINE_HIGH_VOLUME_URL', 'https://earthengine-highvolume.googleapis.com')
   
   try:
      # First, try to initialize without specifying a project (uses default)
      ee.Initialize()
      print("Earth Engine initialized successfully (using default project)")
   except Exception as e:
      print(f"Earth Engine initialization with default project failed: {e}")
      if project_id:
         try:
            # Try with the specified project from .env
            ee.Initialize(project=project_id, opt_url=high_volume_url)
            print(f"Earth Engine initialized successfully with project '{project_id}'")
         except Exception as e2:
            print(f"Earth Engine initialization with project '{project_id}' failed: {e2}")
            print("Attempting authentication...")
            try:
               ee.Authenticate()
               # Try again with project after authentication
               try:
                  ee.Initialize(project=project_id, opt_url=high_volume_url)
                  print(f"Earth Engine initialized successfully after authentication with project '{project_id}'")
               except:
                  ee.Initialize()
                  print("Earth Engine initialized successfully after authentication (using default project)")
            except Exception as e3:
               error_msg = str(e3)
               print(f"Earth Engine authentication/initialization failed: {e3}")
               print("\n" + "="*70)
               print("WARNING: Earth Engine may not be available. Some features may not work.")
               print("="*70)
               
               if "API has not been used" in error_msg or "it is disabled" in error_msg:
                  print("\nACTION REQUIRED: Enable Google Earth Engine API")
                  print("The Google Earth Engine API needs to be enabled in your Google Cloud project.")
                  # Try to extract project ID from error message
                  if "project" in error_msg.lower():
                     # Look for project ID pattern
                     import re
                     project_match = re.search(r'project[=\s]+([a-z0-9-]+)', error_msg, re.IGNORECASE)
                     if project_match:
                        error_project_id = project_match.group(1)
                        print(f"Enable it for project '{error_project_id}' at:")
                        print(f"https://console.developers.google.com/apis/api/earthengine.googleapis.com/overview?project={error_project_id}")
                     else:
                        print("Enable it at:")
                        print("https://console.developers.google.com/apis/api/earthengine.googleapis.com/overview")
                  else:
                     print("Enable it at:")
                     print("https://console.developers.google.com/apis/api/earthengine.googleapis.com/overview")
                  print("\nAfter enabling the API, wait a few minutes for it to propagate, then restart the app.")
               else:
                  print("\nTo fix this:")
                  print("1. Make sure you have authenticated: ee.Authenticate()")
                  print("2. Enable Earth Engine API in your Google Cloud project")
                  print("3. Ensure you have the necessary permissions in Google Cloud Console")
                  print("4. Or use a project you have access to")
               print("="*70 + "\n")
      else:
         print("No EARTH_ENGINE_PROJECT_ID found in environment variables. Attempting authentication...")
         try:
            ee.Authenticate()
            ee.Initialize()
            print("Earth Engine initialized successfully after authentication")
         except Exception as e3:
            error_msg = str(e3)
            print(f"Earth Engine authentication/initialization failed: {e3}")
            print("\n" + "="*70)
            print("WARNING: Earth Engine may not be available. Some features may not work.")
            print("="*70)
            
            if "API has not been used" in error_msg or "it is disabled" in error_msg:
               print("\nACTION REQUIRED: Enable Google Earth Engine API")
               print("The Google Earth Engine API needs to be enabled in your Google Cloud project.")
               # Try to extract project ID from error message
               if "project" in error_msg.lower():
                  # Look for project ID pattern
                  import re
                  project_match = re.search(r'project[=\s]+([a-z0-9-]+)', error_msg, re.IGNORECASE)
                  if project_match:
                     error_project_id = project_match.group(1)
                     print(f"Enable it for project '{error_project_id}' at:")
                     print(f"https://console.developers.google.com/apis/api/earthengine.googleapis.com/overview?project={error_project_id}")
                  else:
                     print("Enable it at:")
                     print("https://console.developers.google.com/apis/api/earthengine.googleapis.com/overview")
               else:
                  print("Enable it at:")
                  print("https://console.developers.google.com/apis/api/earthengine.googleapis.com/overview")
               print("\nAfter enabling the API, wait a few minutes for it to propagate, then restart the app.")
            else:
               print("\nTo fix this:")
               print("1. Make sure you have authenticated: ee.Authenticate()")
               print("2. Enable Earth Engine API in your Google Cloud project")
               print("3. Ensure you have the necessary permissions in Google Cloud Console")
               print("4. Or use a project you have access to")
            print("="*70 + "\n")
    
def getinput():
   if request.method == 'POST':
      l1 = request.form.get('latitude')
      l2 = request.form.get('longitude')
      return float(l1),float(l2)
    
def dwdimg(latitude, longitude):
   zoom = 18
   size = "600x600"
   scale = 2
   style = "feature:all|element:labels|visibility:off" 
   base_url = "https://maps.googleapis.com/maps/api/staticmap"
   output_folder = "static/images/userlocationmap"
   
   # Get Google Maps API key from environment variables
   GOOGLE_MAPS_API_KEY = os.getenv('GOOGLE_MAPS_API_KEY')
   if not GOOGLE_MAPS_API_KEY:
      raise ValueError("GOOGLE_MAPS_API_KEY not found in environment variables. Please set it in your .env file.")

   # Map types and filenames to generate
   map_configs = [
      {"type": "roadmap", "filename": "roadmap.png"},
      {"type": "satellite", "filename": "satellite.png"}
   ]

   # Create the output folder if it doesn't exist
   if not os.path.exists(output_folder):
      os.makedirs(output_folder)
      print(f"Created directory: {output_folder}")
   else:
      print(f"Directory already exists: {output_folder}")

   # Loop through map configurations and fetch images
   for config in map_configs:
      map_type = config["type"]
      output_filename = config["filename"]
      file_path = os.path.join(output_folder, output_filename) # Construct full file path

      # Construct the parameters for the API request
      params = {
         'center': f"{latitude},{longitude}",
         'zoom': zoom,
         'size': size,
         'scale': scale,
         'maptype': map_type,
         'style': style,
         'key': GOOGLE_MAPS_API_KEY
      }

      print(f"\nFetching {map_type} map for {latitude},{longitude}...")

      try:
         # Make the GET request to the Google Maps API
         response = requests.get(base_url, params=params)

         # Check if the request was successful (status code 200)
         response.raise_for_status() # This will raise an HTTPError for bad responses (4xx or 5xx)

         # Save the image content (binary data) to the file
         with open(file_path, 'wb') as f:
               f.write(response.content)
         print(f"Successfully saved: {file_path}")

      except requests.exceptions.RequestException as e:
         # Handle potential errors during the request (network issues, bad status codes)
         print(f"Error fetching {map_type} map: {e}")
         # Print more details if available (like API error messages)
         if hasattr(e, 'response') and e.response is not None:
               # Check if response content is text (often contains error details)
               content_type = e.response.headers.get('Content-Type', '')
               if 'text' in content_type or 'json' in content_type:
                  print(f"Response Status Code: {e.response.status_code}")
                  print(f"Response Text: {e.response.text}")
               else:
                  print(f"Response Status Code: {e.response.status_code} (Binary or unknown content type)")
         print(f"Failed to download {map_type} map. Check your API key, quota, and parameters.")

      except Exception as e:
         # Handle other potential errors (e.g., file system errors)
         print(f"An unexpected error occurred while processing {map_type} map: {e}")


   print(f"\nFinished. Check the '{output_folder}' folder in the Colab file browser.")
