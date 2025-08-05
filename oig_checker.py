import pandas as pd
import os
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.firefox.options import Options
from webdriver_manager.firefox import GeckoDriverManager
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.common.print_page_options import PrintOptions
from tkinter import filedialog, messagebox
import tkinter as tk
from tkinter import ttk
from pathlib import Path
import logging
import base64
import threading

class OIGExclusionsChecker:
    def __init__(self):
        self.driver = None
        self.output_dir = None
        self.setup_logging()
        self.progress_window = None
        self.processed_names = {}  # Track duplicate names
        
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('oig_checker.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    def show_welcome_message(self):
        """Show welcome message and instructions"""
        root = tk.Tk()
        root.withdraw()  # Hide the main window
        
        message = """OIG Exclusions Database Checker

This tool will:
• Read employee names from your CSV/Excel file
• Search each name in the OIG exclusions database  
• Save results as PDF files for compliance

Ready to start?"""
        
        result = messagebox.askokcancel("OIG Exclusions Checker", message)
        root.destroy()
        return result

    def select_employee_data_file(self):
        """Prompt user to select employee data file"""
        root = tk.Tk()
        root.withdraw()
        
        # Show instruction message first
        messagebox.showinfo("Step 1: Select Employee Data File", 
                           "Please select your employee data file (CSV or Excel)\n\n"
                           "File should contain:\n"
                           "• First column: First Name\n"
                           "• Second column: Last Name")
        
        file_path = filedialog.askopenfilename(
            title="Select Employee Data File (CSV or Excel)",
            filetypes=[
                ("CSV files", "*.csv"),
                ("Excel files", "*.xlsx"),
                ("Excel files", "*.xls"),
                ("All files", "*.*")
            ],
            initialdir=os.path.expanduser("~")
        )
        
        root.destroy()
        
        if not file_path:
            messagebox.showwarning("No File Selected", "No file was selected. Exiting.")
            return None
            
        filename = os.path.basename(file_path)
        messagebox.showinfo("File Selected", f"Selected file: {filename}")
        return file_path

    def select_output_directory(self):
        """Prompt user to select output directory"""
        root = tk.Tk()
        root.withdraw()
        
        # Show instruction message first
        messagebox.showinfo("Step 2: Select Output Directory", 
                           "Please select where to save the PDF results\n\n"
                           "A new folder will be created with current month/year")
        
        directory = filedialog.askdirectory(
            title="Select Directory to Save PDF Results",
            initialdir=os.path.expanduser("~")
        )
        
        root.destroy()
        
        if not directory:
            messagebox.showwarning("No Directory Selected", "No directory was selected. Exiting.")
            return None
            
        # Create month-year subdirectory
        current_date = datetime.now()
        month_year = current_date.strftime("%B_%Y")
        self.output_dir = os.path.join(directory, f"OIG_Results_{month_year}")
        
        try:
            os.makedirs(self.output_dir, exist_ok=True)
            messagebox.showinfo("Directory Created", 
                               f"PDF files will be saved to:\n{self.output_dir}")
            self.logger.info(f"Output directory created: {self.output_dir}")
            return self.output_dir
        except Exception as e:
            self.logger.error(f"Failed to create output directory: {e}")
            messagebox.showerror("Error", f"Failed to create output directory: {e}")
            return None

    def confirm_processing(self, names_count, csv_file, output_dir):
        """Show confirmation before starting processing"""
        root = tk.Tk()
        root.withdraw()
        
        message = f"""Ready to Process OIG Database Searches

File: {os.path.basename(csv_file)}
Names to process: {names_count}
Output folder: {os.path.basename(output_dir)}

This will:
• Search each name in the OIG exclusions database
• Save results as PDF files
• Take approximately {names_count * 5} seconds to complete

Continue with processing?"""
        
        result = messagebox.askyesno("Confirm Processing", message)
        root.destroy()
        return result

    def create_progress_window(self, total_names):
        """Create progress window that shows during processing"""
        self.progress_window = tk.Tk()
        self.progress_window.title("OIG Processing - Please Wait")
        self.progress_window.geometry("700x500")
        self.progress_window.resizable(True, True)
        
        # Center the window
        self.progress_window.geometry("+300+200")
        
        # Prevent closing during processing
        self.progress_window.protocol("WM_DELETE_WINDOW", self.on_progress_close)
        
        # Main frame
        main_frame = ttk.Frame(self.progress_window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Processing OIG Database Searches", 
                               font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, 
                                           maximum=100, length=500)
        self.progress_bar.pack(pady=(0, 15))
        
        # Stats frame
        stats_frame = ttk.Frame(main_frame)
        stats_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Progress stats
        self.progress_text_var = tk.StringVar(value=f"0 / {total_names} completed (0%)")
        progress_text = ttk.Label(stats_frame, textvariable=self.progress_text_var, 
                                 font=("Arial", 14, "bold"))
        progress_text.pack()
        
        self.success_rate_var = tk.StringVar(value="Success Rate: 0%")
        success_label = ttk.Label(stats_frame, textvariable=self.success_rate_var, 
                                 font=("Arial", 12))
        success_label.pack(pady=(5, 0))
        
        # Current processing
        current_frame = ttk.LabelFrame(main_frame, text="Current Status", padding="15")
        current_frame.pack(fill=tk.X, pady=(0, 20))
        
        self.current_name_var = tk.StringVar(value="Initializing Firefox browser...")
        current_label = ttk.Label(current_frame, textvariable=self.current_name_var, 
                                 font=("Arial", 12))
        current_label.pack()
        
        # Processing log
        log_frame = ttk.LabelFrame(main_frame, text="Processing Log", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        # Text widget with scrollbar
        text_frame = ttk.Frame(log_frame)
        text_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = tk.Text(text_frame, height=12, font=("Consolas", 10), 
                               bg="#f0f0f0", fg="#333333")
        scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Add initial log entry
        self.add_log_entry("Starting OIG exclusions processing...")
        
        # Close button (disabled initially)
        self.close_btn = ttk.Button(main_frame, text="Processing... Please Wait", 
                                   command=self.close_progress_window, state="disabled")
        self.close_btn.pack(pady=(15, 0))

    def on_progress_close(self):
        """Handle progress window close attempt"""
        if hasattr(self, 'processing_complete') and self.processing_complete:
            self.close_progress_window()
        else:
            messagebox.showinfo("Processing", "Please wait for processing to complete.")

    def add_log_entry(self, message):
        """Add entry to the processing log (thread-safe)"""
        if not self.progress_window:
            return
        
        def _add_log():
            timestamp = datetime.now().strftime("%H:%M:%S")
            log_entry = f"[{timestamp}] {message}\n"
            self.log_text.insert(tk.END, log_entry)
            self.log_text.see(tk.END)
            
        self.progress_window.after(0, _add_log)

    def update_progress(self, current, total, current_name, success_count, status_msg):
        """Update the progress window (thread-safe)"""
        if not self.progress_window:
            return
            
        def _update():
            try:
                # Update progress bar
                percentage = (current / total) * 100
                self.progress_var.set(percentage)
                
                # Update text
                self.progress_text_var.set(f"{current} / {total} completed ({percentage:.1f}%)")
                
                if current > 0:
                    success_rate = (success_count / current) * 100
                    self.success_rate_var.set(f"Success Rate: {success_rate:.1f}% ({success_count}/{current})")
                
                self.current_name_var.set(current_name)
                
                # Add to log
                timestamp = datetime.now().strftime("%H:%M:%S")
                log_entry = f"[{timestamp}] {status_msg}\n"
                self.log_text.insert(tk.END, log_entry)
                self.log_text.see(tk.END)
                
                # Enable close button when complete
                if current >= total:
                    self.close_btn.config(state="normal", text="Close Window")
                    self.current_name_var.set("✅ All processing complete!")
                    self.processing_complete = True
                
            except Exception as e:
                self.logger.error(f"Error updating progress: {e}")
        
        # Schedule update in main thread
        self.progress_window.after(0, _update)

    def close_progress_window(self):
        """Close the progress window"""
        if self.progress_window:
            self.progress_window.destroy()
            self.progress_window = None

    def setup_firefox_driver(self):
        """Setup Firefox driver with automatic GeckoDriver management"""
        self.add_log_entry("Setting up Firefox browser...")
        
        firefox_options = Options()
        firefox_options.add_argument('--headless')  # Run in background
        
        # Add user agent to appear like normal browser
        firefox_options.set_preference("general.useragent.override", 
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:91.0) Gecko/20100101 Firefox/91.0")
        
        try:
            # Clear cache and retry on macOS
            import shutil
            import platform
            
            if platform.system() == 'Darwin':  # macOS
                wdm_cache = os.path.expanduser('~/.wdm')
                if os.path.exists(wdm_cache):
                    shutil.rmtree(wdm_cache)
                    self.add_log_entry("Cleared browser driver cache")
            
            # Automatically download and setup GeckoDriver
            service = Service(GeckoDriverManager().install())
            self.driver = webdriver.Firefox(service=service, options=firefox_options)
            self.add_log_entry("✅ Firefox browser initialized successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize Firefox driver: {e}")
            
            # Fallback: try without service
            try:
                self.driver = webdriver.Firefox(options=firefox_options)
                self.add_log_entry("✅ Firefox browser initialized (system PATH)")
                return True
            except Exception as e2:
                self.add_log_entry(f"❌ Firefox browser failed: {e}")
                messagebox.showerror("Error", 
                    f"Firefox driver failed. Please:\n"
                    f"1. Install Firefox browser\n"
                    f"2. Or install with: brew install firefox\n\n"
                    f"Error: {e}")
                return False

    def read_data_file(self, file_path):
        """Read CSV or Excel file and return names"""
        try:
            self.add_log_entry(f"Reading employee data from {os.path.basename(file_path)}...")
            
            # Determine file type and read accordingly
            if file_path.lower().endswith('.csv'):
                # Read CSV skipping first row (headers)
                df = pd.read_csv(file_path, header=None, skiprows=[0], names=['first_name', 'last_name'])
            elif file_path.lower().endswith(('.xlsx', '.xls')):
                # Read Excel file
                df = pd.read_excel(file_path, header=None, skiprows=[0], names=['first_name', 'last_name'])
            else:
                raise ValueError("Unsupported file format")
            
            # Clean the data
            df['first_name'] = df['first_name'].astype(str).str.strip()
            df['last_name'] = df['last_name'].astype(str).str.strip()
            
            # Remove any rows with missing data
            df = df.dropna()
            
            self.add_log_entry(f"✅ Successfully read {len(df)} employee names")
            self.logger.info(f"Successfully read {len(df)} names from file")
            return df.to_dict('records')
            
        except Exception as e:
            error_msg = f"❌ Error reading data file: {e}"
            self.add_log_entry(error_msg)
            self.logger.error(f"Error reading data file: {e}")
            messagebox.showerror("Error", f"Error reading data file: {e}")
            return None

    def search_oig_database(self, first_name, last_name):
        """Search the OIG exclusions database for a specific name"""
        try:
            # Navigate to the OIG exclusions website
            url = "https://exclusions.oig.hhs.gov/"
            self.driver.get(url)
            time.sleep(2)  # Wait for any redirects
            
            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "ctl00_cpExclusions_txtSPLastName"))
            )
            
            # Find and fill the last name field
            last_name_field = self.driver.find_element(By.ID, "ctl00_cpExclusions_txtSPLastName")
            last_name_field.clear()
            last_name_field.send_keys(last_name)
            
            # Find and fill the first name field
            first_name_field = self.driver.find_element(By.ID, "ctl00_cpExclusions_txtSPFirstName")
            first_name_field.clear()
            first_name_field.send_keys(first_name)
            
            # Click the search button
            search_button = self.driver.find_element(By.ID, "ctl00_cpExclusions_ibSearchSP")
            search_button.click()
            
            # Wait for results page to load
            time.sleep(3)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error searching for {first_name} {last_name}: {e}")
            return False

    def save_page_as_pdf(self, first_name, last_name):
        """Save the current page as PDF with unique filename for duplicates"""
        try:
            # Create unique filename for duplicates
            name_key = f"{first_name.lower()}_{last_name.lower()}"
            
            if name_key in self.processed_names:
                self.processed_names[name_key] += 1
                filename = f"{first_name}-{last_name}-(duplicate-{self.processed_names[name_key]}).pdf"
            else:
                self.processed_names[name_key] = 1
                filename = f"{first_name}-{last_name}.pdf"
            
            filepath = os.path.join(self.output_dir, filename)
            
            # Configure print options
            print_options = PrintOptions()
            print_options.page_ranges = ['1-50']  # Limit pages if needed
            print_options.page_height = 11.7  # A4 height in inches
            print_options.page_width = 8.3   # A4 width in inches
            print_options.margin_top = 0.5
            print_options.margin_bottom = 0.5
            print_options.margin_left = 0.5
            print_options.margin_right = 0.5
            
            # Generate PDF using browser's print functionality
            pdf_data = self.driver.print_page(print_options)
            
            # Decode base64 PDF data and save to file
            pdf_bytes = base64.b64decode(pdf_data)
            with open(filepath, 'wb') as f:
                f.write(pdf_bytes)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving PDF for {first_name} {last_name}: {e}")
            return False

    def process_names(self, names_list):
        """Process all names in the list with progress tracking"""
        total_names = len(names_list)
        successful_searches = 0
        self.processing_complete = False
        
        for i, name_data in enumerate(names_list, 1):
            first_name = name_data['first_name']
            last_name = name_data['last_name']
            
            current_name = f"{first_name} {last_name}"
            status_msg = f"Processing {i}/{total_names}: {current_name}"
            
            self.update_progress(i-1, total_names, f"🔍 Searching: {current_name}", 
                               successful_searches, status_msg)
            
            try:
                # Search the database
                if self.search_oig_database(first_name, last_name):
                    # Save as PDF
                    if self.save_page_as_pdf(first_name, last_name):
                        successful_searches += 1
                        success_msg = f"✅ Completed: {current_name}"
                    else:
                        success_msg = f"⚠️ Search OK, PDF failed: {current_name}"
                else:
                    success_msg = f"❌ Search failed: {current_name}"
                
                self.update_progress(i, total_names, f"✅ Completed: {current_name}", 
                                   successful_searches, success_msg)
                    
                # Small delay between searches
                time.sleep(2)
                
            except Exception as e:
                error_msg = f"❌ Error processing {current_name}: {str(e)}"
                self.update_progress(i, total_names, f"❌ Error: {current_name}", 
                                   successful_searches, error_msg)
                continue
        
        # Final update
        final_msg = f"🎉 Processing complete! {successful_searches}/{total_names} successful"
        self.update_progress(total_names, total_names, "🎉 All Done!", 
                           successful_searches, final_msg)
        
        return successful_searches, total_names

    def run_processing(self, csv_file, names_list):
        """Main processing function (no threading)"""
        try:
            # Setup Firefox driver
            self.update_status("🔧 Initializing Firefox browser...")
            if not self.setup_firefox_driver():
                self.update_status("❌ Failed to initialize browser")
                return
            
            self.update_status("📋 Starting OIG database searches...")
            
            # Process all names
            successful, total = self.process_names(names_list)
            
            # Show completion message
            completion_msg = (f"Processing Complete!\n\n"
                            f"Successfully processed: {successful}/{total} names\n"
                            f"PDFs saved to: {self.output_dir}")
            
            # Schedule message box in main thread
            self.progress_window.after(0, lambda: messagebox.showinfo("Processing Complete", completion_msg))
            
            self.logger.info(f"Processing complete. {successful}/{total} successful")
            
        except Exception as e:
            error_msg = f"Unexpected error: {e}"
            self.logger.error(error_msg)
            # Schedule error message in main thread
            self.progress_window.after(0, lambda: messagebox.showerror("Error", error_msg))
            
        finally:
            if self.driver:
                self.driver.quit()
                self.add_log_entry("🔧 Browser closed")

    def update_status(self, status):
        """Thread-safe status update"""
        if self.progress_window:
            self.progress_window.after(0, lambda: self.current_name_var.set(status))

    def run(self):
        """Main execution function"""
        self.logger.info("Starting OIG Exclusions Checker")
        
        # Step 1: Show welcome message
        if not self.show_welcome_message():
            return
        
        # Step 2: Select employee data file
        csv_file = self.select_employee_data_file()
        if not csv_file:
            return
        
        # Step 3: Select output directory
        output_dir = self.select_output_directory()
        if not output_dir:
            return
        
        # Step 4: Read and validate data
        try:
            # Quick validation read
            if csv_file.lower().endswith('.csv'):
                df = pd.read_csv(csv_file, header=None, skiprows=[0], names=['first_name', 'last_name'])
            else:
                df = pd.read_excel(csv_file, header=None, skiprows=[0], names=['first_name', 'last_name'])
            
            df = df.dropna()
            names_list = df.to_dict('records')
            
            if len(names_list) == 0:
                messagebox.showerror("Error", "No valid names found in the file.")
                return
                
        except Exception as e:
            messagebox.showerror("Error", f"Could not read the data file: {e}")
            return
        
        # Step 5: Confirm processing
        if not self.confirm_processing(len(names_list), csv_file, output_dir):
            messagebox.showinfo("Cancelled", "Processing cancelled by user.")
            return
        
        # Step 6: Create progress window and start processing
        self.create_progress_window(len(names_list))
        
        # Process after window is created (no threading needed)
        self.progress_window.after(100, lambda: self.run_processing(csv_file, names_list))
        
        # Show progress window
        self.progress_window.mainloop()


def main():
    """Main function to run the application"""
    # Suppress TK deprecation warning
    os.environ['TK_SILENCE_DEPRECATION'] = '1'
    
    checker = OIGExclusionsChecker()
    checker.run()


if __name__ == "__main__":
    main()