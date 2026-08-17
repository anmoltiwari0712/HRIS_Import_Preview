from django import forms 

class UploadForm(forms.Form): 
    """
    Form to handle the HRIS CSV file upload.
    Validates that the file has a .csv extension.
    """
    csv_file = forms.FileField( 
        label="HRIS CSV export", 
        help_text="UTF-8 CSV with headers: employee_id, employee_name, email, " 
        "manager_id, manager_email, department.", 
    ) 

    def clean_csv_file(self): 
        """
        Cleans the csv_file field and validates that it ends with a '.csv' extension.
        Raises a ValidationError if the file is not a CSV.
        """
        uploaded_file = self.cleaned_data["csv_file"] 
        if not uploaded_file.name.lower().endswith(".csv"): 
            raise forms.ValidationError("Please upload a .csv file.") 
        return uploaded_file 

 