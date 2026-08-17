import os 

 

from django.core.files.uploadedfile import SimpleUploadedFile 

from django.test import TestCase 

from django.urls import reverse 

 

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample_from_exercise.csv") 

 

 

class UploadViewTests(TestCase): 

    def test_get_shows_upload_form(self): 

        response = self.client.get(reverse("importpreview:upload")) 

        self.assertEqual(response.status_code, 200) 

        self.assertContains(response, "Upload an HRIS CSV export") 

 

    def test_post_valid_csv_shows_results(self): 

        with open(FIXTURE_PATH, "rb") as fh: 

            upload = SimpleUploadedFile("sample.csv", fh.read(), content_type="text/csv") 

 

        response = self.client.post(reverse("importpreview:upload"), {"csv_file": upload}) 

        self.assertEqual(response.status_code, 200) 

        self.assertContains(response, "sample.csv") 

        result = response.context["result"] 

        self.assertEqual(result.total_rows, 25) 

        self.assertEqual(len(result.errors), 2) 

        self.assertEqual({e.employee_id for e in result.cyclic_employees}, {"DIV-1701", "DIV-1702", "DIV-1703"}) 

 

    def test_post_non_csv_extension_is_rejected(self): 

        upload = SimpleUploadedFile("sample.txt", b"whatever", content_type="text/plain") 

        response = self.client.post(reverse("importpreview:upload"), {"csv_file": upload}) 

        self.assertEqual(response.status_code, 200) 

        self.assertContains(response, "Please upload a .csv file") 

 

    def test_post_malformed_csv_shows_friendly_error_not_a_500(self): 

        upload = SimpleUploadedFile("broken.csv", b"", content_type="text/csv") 

        response = self.client.post(reverse("importpreview:upload"), {"csv_file": upload}) 

        self.assertEqual(response.status_code, 200) 

        self.assertContains(response, "empty") 

 

 