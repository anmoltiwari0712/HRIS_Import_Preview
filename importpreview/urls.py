from django.urls import path 

from .views import UploadView 

# Define namespace for URL reversing
app_name = "importpreview" 

urlpatterns = [ 
    # Root URL of the app points to the single file upload and preview page
    path("", UploadView.as_view(), name="upload"), 
] 

 