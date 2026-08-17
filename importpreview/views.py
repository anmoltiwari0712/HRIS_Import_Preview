from django.shortcuts import render 
from django.views import View 

from .core.parsing import MalformedCSVError 
from .core.preview import run_preview 
from .forms import UploadForm 


class UploadView(View): 
    """ 
    View handles the CSV upload workflow:
    - GET: Renders a form for importing an HRIS CSV export.
    - POST: Validates the file, runs the hierarchy analysis/validation in-memory,
            and displays the resulting preview.
    Note: No data is saved to a database.
    """ 

    upload_template = "importpreview/upload.html" 
    results_template = "importpreview/results.html" 

    def get(self, request): 
        """Renders the file upload form page."""
        return render(request, self.upload_template, {"form": UploadForm()}) 

    def post(self, request): 
        """
        Validates the uploaded file form, processes the CSV file, and renders the 
        analysis/preview results. Redirects back to form with errors on failure.
        """
        form = UploadForm(request.POST, request.FILES) 

        if not form.is_valid(): 
            # Re-render form with validation errors if the uploaded file is invalid
            return render(request, self.upload_template, {"form": form}) 

        uploaded_file = form.cleaned_data["csv_file"] 
        try: 
            # Parse CSV, analyze hierarchy, and run validations in-memory
            result = run_preview(uploaded_file) 
        except MalformedCSVError as exc: 
            # Catch structural errors in the CSV (e.g. invalid columns/delimiters)
            form.add_error("csv_file", str(exc)) 
            return render(request, self.upload_template, {"form": form}) 

        # Render preview containing parsed records, hierarchy trees, and validation alerts
        return render( 
            request, 
            self.results_template, 
            {"result": result, "filename": uploaded_file.name}, 
        ) 

 