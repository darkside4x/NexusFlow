# Nexus Flow - Email Automation Application

A desktop application for automated and bulk email operations, featuring distinct modules for different use cases.

## Features

- **Cert Mailer**: Send personalized certificates via email
- **Pass Mailer**: Send passes via email
- **Reminder Mailer**: Send reminder emails with scheduling
- **Common Mailer**: General mass mailings with special occasion support
- **Settings**: Configure email providers, themes, and application settings

## Installation

1. Install Python 3.8 or higher
2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Application

```bash
python main.py
```

## First Time Setup

1. **Configure Email Settings**: 
   - Go to Settings (⚙ button on main screen)
   - Configure at least one email provider:
     - **Outlook**: Enter your Outlook email and password
     - **Gmail**: Enter your Gmail and App Specific Password (generate from Google Account settings)
     - **Custom**: Enter SMTP host, port, email, and password
   - Save settings

2. **Prepare CSV Files**:
   - CSV files should contain at least an `email` column
   - For Cert/Pass Mailer, include a `name` column
   - Example format:
     ```csv
     name,email
     John Doe,john@example.com
     Jane Smith,jane@example.com
     ```

3. **Create Email Templates**:
   - Use plain text (.txt) or HTML (.html) files
   - Use `{name}`, `{email}`, or other column names as variables
   - Example template:
     ```
     Dear {name},
     
     Your certificate is attached.
     
     Best regards,
     Nexus Flow
     ```

## Usage Guide

### Cert Mailer / Pass Mailer
1. Select mail server (Gmail, Outlook, or Custom)
2. Select CSV file with recipient data
3. Select email template
4. Select certificate/pass folder (files should match recipient names)
5. Enter email subject
6. Click "SEND CERTS" or "SEND PASSES"
7. View output terminal for status
8. Export results as CSV or PDF

### Reminder Mailer
1. Select email provider
2. Select CSV file
3. Enter email subject
4. Select email template
5. Optionally enable scheduling and set time
6. Click "Send it" for immediate sending or "Schedule it" for later
7. View output terminal and export results

### Common Mailer
1. Select special occasion (Diwali, Christmas, etc.) or Custom
2. Enable "Automatic on date" to auto-set occasion date
3. Set scheduled date and time (optional)
4. Enter email subject
5. Select email template
6. Click "Send it" to send emails
7. Select recipient CSV when prompted

## Architecture

- **Entry Point**: `main.py` (can be compiled to `nexusflow.exe`)
- **Splash Screen**: Animated Technexus logo
- **Main Screen**: Navigation hub for all modules
- **Settings**: Global configuration (Screen 0)
- **Mailer Modules**: Screens 1-4 for different email operations

## Email Providers Supported

- **Outlook**: Uses smtp-mail.outlook.com (port 587)
- **Gmail**: Uses smtp.gmail.com (port 587) - requires App Specific Password
- **Custom SMTP**: Configure your own SMTP server

## Export Options

- **CSV Export**: Export email logs as CSV files
- **PDF Export**: Export email logs as formatted PDF reports

## Configuration

Settings are stored in `~/.nexusflow/config.json` and include:
- Email provider credentials
- Theme preferences
- Last used file paths

## Example Files

See `examples/` directory for sample CSV and template files.

## Notes

- For Gmail, you need to generate an App Specific Password from your Google Account settings
- Certificate/Pass files should be named to match recipient names for automatic attachment
- Email templates support variable substitution using `{column_name}` syntax
- Scheduled emails require the application to remain running

