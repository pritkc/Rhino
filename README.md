# Rhino - Job Application Tracking System

A comprehensive AI-powered job application tracking system that automatically parses emails from Gmail to track job applications, interview schedules, and application statuses.

## Features

- 🔐 **Secure Gmail Integration**: OAuth 2.0 authentication with read-only Gmail permissions
- 🤖 **AI-Powered Email Parsing**: Automatically extract job application data from emails
- 📊 **Interactive Dashboard**: Real-time analytics and visualizations
- 🔍 **Advanced Search & Filtering**: Find applications by status, company, location, and more
- 📱 **Responsive Design**: Works seamlessly on desktop, tablet, and mobile
- 🔄 **Automated Status Tracking**: Monitor application progress automatically
- 📈 **Progress Analytics**: Track response rates, application timeline, and success metrics
- 📋 **Kanban & Table Views**: Multiple ways to visualize your applications
- 🎯 **Smart Categorization**: AI automatically links emails to applications

## Architecture

- **Backend**: FastAPI with PostgreSQL database and Redis caching
- **Frontend**: React.js with TypeScript and Tailwind CSS
- **AI Processing**: Hugging Face Transformers for email parsing and entity extraction
- **Task Queue**: Celery with RabbitMQ for background email processing
- **Authentication**: Secure OAuth 2.0 with Google APIs
- **Deployment**: Docker containers with nginx reverse proxy

## Prerequisites

- Docker and Docker Compose
- Google Cloud Console project with Gmail API enabled
- (Optional) Hugging Face API key for enhanced AI processing

## Quick Start

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/rhino.git
   cd rhino
   ```

2. **Set up Google OAuth**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select an existing one
   - Enable the Gmail API
   - Create OAuth 2.0 credentials
   - Add `http://localhost:8000/auth/callback` to authorized redirect URIs

3. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your Google OAuth credentials
   ```

4. **Start the services**
   ```bash
   make setup  # Creates .env if it doesn't exist
   make build  # Build Docker containers
   make start  # Start all services
   ```

5. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

## Environment Configuration

Create a `.env` file with the following variables:

```bash
# Google OAuth (Required)
GOOGLE_CLIENT_ID=your_google_client_id_here
GOOGLE_CLIENT_SECRET=your_google_client_secret_here

# JWT Secret (Required)
JWT_SECRET=your_long_secure_random_string_here

# Database (Optional - defaults provided)
DATABASE_URL=postgresql://rhino_user:rhino_password@postgres:5432/rhino

# AI Processing (Optional)
HUGGINGFACE_API_KEY=your_huggingface_api_key_here

# Other configurations use sensible defaults
```

## Development Setup

### Backend Development

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload
```

### Frontend Development

```bash
cd frontend
npm install
npm start
```

### Running Background Tasks

```bash
# Start Celery worker
celery -A app.celery_app worker --loglevel=info

# Start Celery beat (scheduler)
celery -A app.celery_app beat --loglevel=info
```

## Available Commands

```bash
make help          # Show all available commands
make build         # Build Docker containers
make start         # Start all services
make stop          # Stop all services
make restart       # Restart all services
make logs          # View logs
make clean         # Clean up containers and volumes
make migrate       # Run database migrations
make shell         # Open backend Python shell
make test          # Run all tests
make lint          # Run linting
make format        # Format code
```

## Usage Guide

### First Time Setup

1. **Login**: Visit the application and click "Continue with Google"
2. **Grant Permissions**: Allow read-only access to your Gmail
3. **Email Sync**: The system will automatically start syncing your emails
4. **Review Applications**: Check the auto-detected applications and add any missing ones

### Adding Applications Manually

1. Go to the Applications page
2. Click "Add Application"
3. Fill in the details (company, position, date, etc.)
4. The system will try to link related emails automatically

### Managing Applications

- **Update Status**: Change application status as you progress
- **Add Notes**: Keep track of important information
- **Schedule Follow-ups**: Set reminders for important dates
- **View Timeline**: See the complete history of each application

### Email Processing

The system automatically:
- Fetches new emails based on your configured frequency
- Classifies emails as job-related or not
- Extracts key information (company, position, dates, contacts)
- Links emails to existing applications or creates new ones
- Updates application statuses based on email content

## Security & Privacy

- **Read-only Gmail Access**: Only reads emails, never sends or modifies
- **Encrypted Storage**: All tokens and sensitive data encrypted at rest
- **GDPR/CCPA Compliant**: Full data export and deletion capabilities
- **Secure Authentication**: OAuth 2.0 with automatic token refresh
- **No Email Storage**: Only metadata stored, not full email content
- **Data Retention**: Configurable retention policies for privacy

## Production Deployment

### Using Docker Compose (Recommended)

```bash
# Copy production environment file
cp .env.example .env.prod
# Edit .env.prod with production values

# Deploy with production configuration
make prod-build
make prod-start
```

### Manual Deployment

1. **Database**: Set up PostgreSQL with the schema from `backend/database/init.sql`
2. **Redis**: Set up Redis for caching and session storage
3. **RabbitMQ**: Set up RabbitMQ for task queue
4. **Backend**: Deploy FastAPI app with Gunicorn
5. **Frontend**: Build React app and serve with nginx
6. **Background Tasks**: Run Celery worker and beat processes
7. **Reverse Proxy**: Configure nginx or similar for routing

### Environment Variables for Production

```bash
ENVIRONMENT=production
DEBUG=false
DATABASE_URL=postgresql://user:pass@host:port/db
REDIS_URL=redis://host:port
RABBITMQ_URL=amqp://user:pass@host:port
# ... other production configurations
```

## API Documentation

The API documentation is available at `/docs` when running the backend. Key endpoints include:

- **Authentication**: `/auth/*` - OAuth flow and token management
- **Applications**: `/applications/*` - CRUD operations for applications
- **Dashboard**: `/dashboard/*` - Analytics and dashboard data
- **Emails**: `/emails/*` - Email management and processing
- **Users**: `/users/*` - User profile and preferences

## Troubleshooting

### Common Issues

1. **OAuth Error**: Ensure redirect URI matches exactly in Google Console
2. **Database Connection**: Check PostgreSQL is running and credentials are correct
3. **Email Sync Not Working**: Verify Gmail API is enabled and tokens are valid
4. **AI Processing Slow**: Consider adding Hugging Face API key for faster processing

### Logs

```bash
# View all logs
make logs

# View specific service logs
docker-compose logs backend
docker-compose logs frontend
docker-compose logs celery_worker
```

### Database Access

```bash
# Access PostgreSQL directly
docker-compose exec postgres psql -U rhino_user -d rhino

# Run database migrations
make migrate

# Reset database (WARNING: Deletes all data)
make clean
make start
make migrate
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 for Python code
- Use TypeScript for frontend development
- Write tests for new features
- Update documentation for API changes
- Use conventional commits for commit messages

## Roadmap

- [ ] **Email Templates**: Customizable email response templates
- [ ] **Calendar Integration**: Sync interview dates with Google Calendar
- [ ] **Browser Extension**: Quick application tracking from job sites
- [ ] **Mobile App**: Native iOS and Android applications
- [ ] **Team Features**: Share applications with team members
- [ ] **Advanced Analytics**: More detailed reporting and insights
- [ ] **Integrations**: Connect with LinkedIn, Indeed, and other job platforms
- [ ] **AI Improvements**: Better email parsing and application matching

## Support

- **Documentation**: Check this README and API docs
- **Issues**: Report bugs and feature requests on GitHub Issues
- **Discussions**: Join GitHub Discussions for questions and ideas

## License

MIT License - see [LICENSE](LICENSE) file for details.

---

**Made with ❤️ for job seekers everywhere**
