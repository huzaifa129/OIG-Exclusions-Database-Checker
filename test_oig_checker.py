import unittest
import tempfile
import os
import pandas as pd
from pathlib import Path
import shutil
from unittest.mock import patch, MagicMock
import sys

# Add the current directory to Python path to import our module
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from oig_checker import OIGExclusionsChecker
except ImportError:
    print("Error: Cannot import oig_checker.py. Make sure it's in the same directory.")
    sys.exit(1)

class TestOIGChecker(unittest.TestCase):
    
    def setUp(self):
        """Setup test environment"""
        self.checker = OIGExclusionsChecker()
        self.test_dir = tempfile.mkdtemp()
        # Use the actual file path provided by user
        self.sample_csv = Path("/Users/________/Projects/oig-exclusions-checker/example_data/sample_names.csv") ## Write your directory Name here
        
    def tearDown(self):
        """Cleanup test environment"""
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
        if self.checker.driver:
            self.checker.driver.quit()
    
    def test_csv_file_exists(self):
        """Test that sample CSV file exists"""
        self.assertTrue(self.sample_csv.exists(), f"Sample CSV file not found at {self.sample_csv}")
    
    def test_read_data_file(self):
        """Test CSV reading functionality using correct method name"""
        if not self.sample_csv.exists():
            self.skipTest(f"Sample CSV file not found at {self.sample_csv}")
            
        names_list = self.checker.read_data_file(str(self.sample_csv))
        
        self.assertIsNotNone(names_list, "Failed to read CSV file")
        self.assertGreater(len(names_list), 0, "CSV file appears to be empty")
        
        # Check first entry structure
        first_entry = names_list[0]
        self.assertIn('first_name', first_entry, "Missing first_name column")
        self.assertIn('last_name', first_entry, "Missing last_name column")
        
        print(f"✅ Successfully read {len(names_list)} names from CSV")
        print(f"   Sample entry: {first_entry['first_name']} {first_entry['last_name']}")
        
        return names_list  # Return for use in other tests
    
    def test_csv_data_integrity(self):
        """Test CSV data quality"""
        if not self.sample_csv.exists():
            self.skipTest(f"Sample CSV file not found at {self.sample_csv}")
            
        names_list = self.checker.read_data_file(str(self.sample_csv))
        
        for i, entry in enumerate(names_list):
            with self.subTest(row=i):
                self.assertIsInstance(entry['first_name'], str, f"Row {i}: first_name not string")
                self.assertIsInstance(entry['last_name'], str, f"Row {i}: last_name not string")
                self.assertNotEqual(entry['first_name'].strip(), '', f"Row {i}: empty first_name")
                self.assertNotEqual(entry['last_name'].strip(), '', f"Row {i}: empty last_name")
    
    def test_firefox_driver_setup(self):
        """Test Firefox driver initialization"""
        try:
            result = self.checker.setup_firefox_driver()
            if result:
                print("✅ Firefox driver setup successful")
                self.assertTrue(result)
                self.assertIsNotNone(self.checker.driver)
            else:
                print("⚠️  Firefox driver setup failed (Firefox may not be installed)")
                self.skipTest("Firefox driver not available")
        except Exception as e:
            print(f"⚠️  Firefox driver test skipped: {e}")
            self.skipTest(f"Firefox driver not available: {e}")
    
    def test_logging_setup(self):
        """Test logging configuration"""
        self.assertIsNotNone(self.checker.logger)
        
        # Test log message
        self.checker.logger.info("Test log message")
        
        # Check if log file was created
        log_file = Path("oig_checker.log")
        if log_file.exists():
            print("✅ Logging setup successful")
        else:
            print("⚠️  Log file not found (may be expected in test environment)")

class TestOIGIntegration(unittest.TestCase):
    """Integration test with actual OIG database"""
    
    def setUp(self):
        self.checker = OIGExclusionsChecker()
        self.test_dir = tempfile.mkdtemp()
        self.sample_csv = Path("/Users/________/Projects/oig-exclusions-checker/example_data/sample_names.csv") ## write your directory name here
        
    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
        if self.checker.driver:
            self.checker.driver.quit()
    
    def test_full_oig_checker_workflow(self):
        """Test complete OIG checker workflow with real data"""
        print(f"\n🧪 Running full OIG checker test with {self.sample_csv}")
        
        # Check if CSV exists
        if not self.sample_csv.exists():
            self.skipTest(f"Sample CSV not found at {self.sample_csv}")
        
        try:
            # Step 1: Read CSV data
            print("📂 Reading CSV data...")
            names_list = self.checker.read_data_file(str(self.sample_csv))
            self.assertIsNotNone(names_list, "Failed to read CSV file")
            self.assertGreater(len(names_list), 0, "No names found in CSV")
            print(f"✅ Read {len(names_list)} names from CSV")
            
            # Step 2: Setup Firefox driver
            print("🔧 Setting up Firefox driver...")
            driver_setup = self.checker.setup_firefox_driver()
            if not driver_setup:
                self.skipTest("Firefox driver setup failed - install Firefox browser")
            print("✅ Firefox driver ready")
            
            # Step 3: Set output directory
            self.checker.output_dir = self.test_dir
            print(f"📁 Output directory: {self.test_dir}")
            
            # Step 4: Test with first name only (limit test scope)
            test_name = names_list[0]
            first_name = test_name['first_name']
            last_name = test_name['last_name']
            
            print(f"🔍 Testing search for: {first_name} {last_name}")
            
            # Step 5: Search OIG database
            search_result = self.checker.search_oig_database(first_name, last_name)
            self.assertTrue(search_result, f"OIG search failed for {first_name} {last_name}")
            print("✅ OIG database search successful")
            
            # Step 6: Save PDF
            pdf_result = self.checker.save_page_as_pdf(first_name, last_name)
            self.assertTrue(pdf_result, f"PDF creation failed for {first_name} {last_name}")
            print("✅ PDF creation successful")
            
            # Step 7: Verify PDF file
            pdf_path = Path(self.test_dir) / f"{first_name}-{last_name}.pdf"
            self.assertTrue(pdf_path.exists(), f"PDF file not found: {pdf_path}")
            self.assertGreater(pdf_path.stat().st_size, 1000, "PDF file too small (likely corrupted)")
            print(f"✅ PDF verified: {pdf_path} ({pdf_path.stat().st_size} bytes)")
            
            print("🎉 Full OIG checker workflow test PASSED!")
            
        except Exception as e:
            self.fail(f"OIG checker workflow test failed: {e}")
    
    def test_multiple_names_processing(self):
        """Test processing multiple names (first 3 from CSV)"""
        print("\n🧪 Testing multiple names processing...")
        
        if not self.sample_csv.exists():
            self.skipTest(f"Sample CSV not found at {self.sample_csv}")
        
        try:
            # Read CSV
            names_list = self.checker.read_data_file(str(self.sample_csv))
            if not names_list or len(names_list) == 0:
                self.skipTest("No names found in CSV")
            
            # Setup
            if not self.checker.setup_firefox_driver():
                self.skipTest("Firefox driver setup failed")
            
            self.checker.output_dir = self.test_dir
            
            # Test first 3 names (or all if fewer)
            test_count = min(3, len(names_list))
            successful_count = 0
            
            print(f"Processing first {test_count} names...")
            
            for i in range(test_count):
                name_data = names_list[i]
                first_name = name_data['first_name']
                last_name = name_data['last_name']
                
                print(f"  {i+1}/{test_count}: {first_name} {last_name}")
                
                try:
                    # Search and save
                    if (self.checker.search_oig_database(first_name, last_name) and 
                        self.checker.save_page_as_pdf(first_name, last_name)):
                        successful_count += 1
                        print(f"    ✅ Success")
                    else:
                        print(f"    ❌ Failed")
                except Exception as e:
                    print(f"    ❌ Error: {e}")
                
                # Small delay between searches
                import time
                time.sleep(2)
            
            print(f"🎉 Multiple names test: {successful_count}/{test_count} successful")
            
            # Verify at least one was successful
            self.assertGreater(successful_count, 0, "No names were processed successfully")
            
        except Exception as e:
            self.fail(f"Multiple names processing test failed: {e}")

def run_tests():
    """Run all tests with detailed output"""
    print("🚀 Running OIG Checker Tests")
    print("=" * 50)
    
    # Create test suite
    suite = unittest.TestSuite()
    
    # Add unit tests
    suite.addTest(unittest.makeSuite(TestOIGChecker))
    
    # Ask about integration tests
    integration_choice = input("\n🌐 Run OIG integration tests? (requires Firefox and internet) [y/N]: ").lower().strip()
    if integration_choice in ['y', 'yes']:
        suite.addTest(unittest.makeSuite(TestOIGIntegration))
        print("⚠️  Integration tests will make real requests to OIG database")
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Summary
    print("\n" + "=" * 50)
    if result.wasSuccessful():
        print("🎉 All tests passed!")
    else:
        print(f"❌ {len(result.failures)} failures, {len(result.errors)} errors")
        
    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)