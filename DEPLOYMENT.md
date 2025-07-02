# Database Analytics Platform - Deployment Guide

## DigitalOcean App Platform Deployment

### Prerequisites
1. DigitalOcean Account
2. GitHub repository with your code
3. OpenAI API Key
4. PandasAI API Key

### Deployment Steps

#### 1. Push to GitHub
```bash
git add .
git commit -m "Add deployment configuration"
git push origin main
```

#### 2. Create App on DigitalOcean
1. Go to [DigitalOcean Apps](https://cloud.digitalocean.com/apps)
2. Click "Create App"
3. Choose "GitHub" as source
4. Select your repository and branch (main)
5. DigitalOcean will auto-detect it's a Python app

#### 3. Configure Environment Variables
In the App Platform dashboard, add these environment variables:
- `OPENAI_API_KEY`: Your OpenAI API key
- `PANDASAI_API_KEY`: Your PandasAI API key

#### 4. Configure App Settings
- **Name**: database-analytics-platform
- **Plan**: Basic ($5/month is sufficient for team use)
- **Region**: Choose closest to your team

#### 5. Deploy
- Click "Create Resources"
- Wait for deployment (5-10 minutes)
- Your app will be available at: `https://your-app-name.ondigitalocean.app`

### Alternative: Droplet Deployment

If you prefer more control, you can deploy on a DigitalOcean Droplet:

#### 1. Create Droplet
- Ubuntu 22.04 LTS
- $6/month plan (1GB RAM)
- Add your SSH key

#### 2. Setup Server
```bash
# Connect to droplet
ssh root@your-droplet-ip

# Update system
apt update && apt upgrade -y

# Install Python and pip
apt install python3 python3-pip nginx -y

# Clone your repository
git clone https://github.com/yourusername/talk-to-db.git
cd talk-to-db

# Install dependencies
pip3 install -r requirements.txt

# Create environment file
nano .env
# Add your API keys:
# OPENAI_API_KEY=your_key_here
# PANDASAI_API_KEY=your_key_here
```

#### 3. Setup Systemd Service
```bash
sudo nano /etc/systemd/system/streamlit.service
```

Add this content:
```ini
[Unit]
Description=Streamlit App
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/talk-to-db
ExecStart=/usr/local/bin/streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0
Restart=always

[Install]
WantedBy=multi-user.target
```

#### 4. Setup Nginx Reverse Proxy
```bash
sudo nano /etc/nginx/sites-available/streamlit
```

Add this content:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

#### 5. Enable and Start Services
```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/streamlit /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# Start Streamlit service
sudo systemctl enable streamlit
sudo systemctl start streamlit
sudo systemctl status streamlit
```

### Team Access

#### Option 1: Public with Authentication
- Deploy publicly but add simple authentication
- Use Streamlit's built-in authentication features

#### Option 2: VPN Access
- Keep the app private
- Set up DigitalOcean VPC
- Team connects via VPN

#### Option 3: IP Whitelist
- Configure firewall to only allow team IP addresses
- Good for office-based teams

### Cost Estimates
- **App Platform**: $5-12/month
- **Droplet**: $6-12/month  
- **Data transfer**: Usually minimal for internal use

### Security Notes
1. Never commit API keys to GitHub
2. Use environment variables for sensitive data
3. Consider adding basic authentication
4. Regular security updates
5. Monitor usage and costs

### Monitoring
- DigitalOcean provides basic monitoring
- Set up alerts for downtime
- Monitor resource usage

## Quick Start (App Platform)
1. Push code to GitHub
2. Create new App on DigitalOcean
3. Connect GitHub repo
4. Add environment variables
5. Deploy!

Your team will be able to access the app at the provided URL.
