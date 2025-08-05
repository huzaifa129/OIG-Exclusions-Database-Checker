# OIG Exclusions Database Checker

Automates searching the [OIG Exclusions Database](https://exclusions.oig.hhs.gov/) for multiple employees from CSV/Excel files and saves results as PDFs for compliance purposes.

## 🚀 Quick Start

### Windows Users
1. **Download** the executable from [Releases](../../releases): `OIG_Checker.exe`
2. **Prepare your file**: CSV or Excel with employee names (First Name, Last Name columns)
3. **Run**: Double-click `OIG_Checker.exe` and follow the prompts

### macOS Users
1. **Download** the executable from [Releases](../../releases): `OIG_Checker`
2. **Make executable**: 
   ```bash
   chmod +x ~/Downloads/OIG_Checker
   ./OIG_Checker
   ```
3. **Alternative**: Use Python method below if executable doesn't work

## 📋 Requirements

- **Firefox browser** (required for web automation)
- **Python 3.8+** (for running from source)
- **Internet connection**

## 📁 File Format

Your CSV/Excel file should contain employee names:

| First Name | Last Name |
|------------|-----------|
| John       | Smith     |
| Jane       | Doe       |
| Mike       | Johnson   |

- First column: First names
- Second column: Last names  
- Headers optional (auto-detected)
- Supports .csv, .xlsx, .xls files

## 🔧 Installation Methods

### Method 1: One-Click Setup (Recommended)

**Windows:**
```cmd
python setup.py
```

**macOS/Linux:**
```bash
python3 setup.py
```

This will:
- Create virtual environment
- Install all dependencies
- Test the application
- Build executable (optional)

### Method 2: Manual Installation

```bash
# Clone repository
git clone https://github.com/yourusername/oig-exclusions-checker.git
cd oig-exclusions-checker

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run application
python oig_checker.py
```

### Method 3: Run from Source (Simple)

If you have Python and Firefox installed:

```bash
# Install dependencies
pip install pandas selenium webdriver-manager

# Run directly
python oig_checker.py
```

## 🏗️ Building Executable

After setup, build your own executable:

**Windows:**
```cmd
pyinstaller --onefile --windowed --name "OIG_Checker" oig_checker.py
```

**macOS:**
```bash
pyinstaller --onefile --windowed --name "OIG_Checker" --target-arch universal2 oig_checker.py
```

Executable will be in `dist/` folder.

## 📤 Output

- **PDFs**: Saved as `FirstName-LastName.pdf`
- **Organization**: Stored in `OIG_Results_MonthYear/` folder
- **Duplicates**: Handled with `(duplicate-N)` suffix
- **Logs**: Created for troubleshooting (`oig_checker.log`)

## 🔍 How It Works

1. **Upload**: Select your employee CSV/Excel file
2. **Output**: Choose where to save PDF results
3. **Search**: Automatically searches OIG database for each name
4. **Save**: Downloads search results as PDF files
5. **Compliance**: Each PDF shows official OIG search results

## 🚨 Troubleshooting

### Common Issues

**"Firefox driver error"**
- Install Firefox browser from [firefox.com](https://firefox.com)
- macOS: `brew install firefox`

**"Permission denied"**
- Run as administrator (Windows)
- Check folder write permissions

**"CSV error"** 
- Ensure file has names in first two columns
- Remove empty rows
- Check file isn't open in Excel

**"Module not found"**
- Activate virtual environment first
- Run `pip install -r requirements.txt`

### Platform-Specific

**Windows:**
- Install Firefox from official website
- Use Command Prompt or PowerShell
- Run as administrator if permission issues

**macOS:**
- Install Firefox: `brew install firefox` or download
- May need to allow unsigned executable in Security settings
- Use Terminal for command line operations

**Linux:**
- Install Firefox: `sudo apt install firefox` (Ubuntu/Debian)
- May need additional packages: `python3-venv python3-pip`

## ⚙️ Configuration

The application includes built-in settings:
- **Search delay**: 2 seconds between searches (respectful rate limiting)
- **Browser mode**: Headless (runs in background)
- **PDF settings**: A4 format with margins
- **Auto-retry**: Handles temporary network issues

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -am 'Add feature'`
4. Push branch: `git push origin feature-name`
5. Submit pull request

## 📝 License

This project is licensed under the MIT License - see [LICENSE](LICENSE) file for details.

## ⚖️ Legal & Compliance

- **Purpose**: Compliance checking for healthcare exclusions
- **Rate limiting**: Built-in delays respect OIG server policies
- **Data handling**: No data stored or transmitted except to OIG website
- **Automation**: Uses official OIG website search functionality

## 📞 Support

- **Issues**: Report bugs via GitHub Issues
- **Documentation**: See this README and code comments
- **Logs**: Check `oig_checker.log` for detailed error information

---

**Note**: This tool automates manual searches that could be performed on the OIG website. Always verify critical results manually for important compliance decisions.