AI-Powered Soil Analytics System - Web UI screenshots
Captured 4 December 2026 from the running application (http://127.0.0.1:8000)
with a live PostgreSQL 16 database.

WHAT EACH SCREENSHOT SHOWS
--------------------------
01_Login_Page.png                  Login screen
02_Registration_Page.png           Farmer registration form, filled in
03_Soil_Test_Form.png              Blank soil test form (N, P, K, pH, organic matter, moisture)
04_Form_Validation_Errors.png      Per-field errors after submitting out-of-range values
05_Soil_Test_Form_Filled.png       The same form with valid values entered
06_Soil_Parameters_Evaluation.png  Saved soil test with low/medium/high status per nutrient
07_Crop_Guidance_RuleBased.png     Rule-based interpretation: nutrient bands, pH class,
                                   example crops for that pH range
08_ImageUpload_Page.png            Soil image upload screen
09_Invalid_Image_Rejected.png      A text file renamed .jpg, rejected by the server
10_Server_Validation_Checks.png    All eight server-side validation checks passing
11_OpenCV_Preprocessing_Result.png Full result page after upload and preprocessing
12_OpenCV_Before_After.png         The before/after comparison on its own
13_Image_Quality_And_Colour.png    Quality metrics and colour statistics from OpenCV
14_Dashboard.png                   Dashboard: soil colour record, counts, averages, recent items
15_History_Soil_Tests.png          Soil test history table
16_History_Soil_Images.png         Uploaded image history
17_Image_Record_Detail.png         One stored image record in full, including SHA-256
18_Soil_Test_With_Linked_Image.png A soil test showing its linked photo (PostgreSQL relationship)
19_Mobile_Dashboard.png            Dashboard at phone width

HOW THESE MAP TO THE FOUR ASSIGNED TASKS
----------------------------------------
1. Soil image upload API and server-side validation  ->  08, 09, 10
2. Soil test data API (NPK, pH, organic matter, moisture)  ->  03, 04, 05, 06, 15
3. OpenCV image preprocessing  ->  11, 12, 13
4. PostgreSQL integration for soil records and images  ->  14, 16, 17, 18

POINTS TO BE CLEAR ABOUT
------------------------
* The uploaded soil images are SYNTHETIC TEXTURES generated with NumPy and OpenCV,
  not photographs of soil. They are real image files that passed the real validation
  and went through the real OpenCV pipeline, so the processing results, metrics and
  database records are genuine - but no soil dataset has been collected yet.

* Screenshot 07 is a RULE-BASED DEMONSTRATION, not a trained model and not validated
  agronomic advice. The application labels it that way on screen. Nutrient values are
  never estimated from photographs.

* The farmer account ("Asha Patil") and the soil readings are example data entered to
  demonstrate the interface. They are not from a soil-testing laboratory.
