"""Export service for generating data exports in various formats."""

import csv
import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

import pandas as pd
from sqlalchemy import and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.models import Application, Contact, KeyDate, StatusUpdate
from app.schemas import DashboardFilters


class ExportService:
    """Service for exporting application data in various formats."""
    
    def __init__(self):
        self.export_dir = "exports"
        os.makedirs(self.export_dir, exist_ok=True)
    
    async def export_applications(
        self,
        user_id: UUID,
        format: str,
        filters: Optional[DashboardFilters] = None,
        fields: Optional[List[str]] = None,
        db: AsyncSession = None,
    ) -> str:
        """Export applications in specified format."""
        try:
            # Get applications with filters
            applications = await self._get_filtered_applications(user_id, filters, db)
            
            # Convert to export format
            export_data = await self._prepare_export_data(applications, fields, db)
            
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"applications_{user_id}_{timestamp}.{format}"
            filepath = os.path.join(self.export_dir, filename)
            
            # Export based on format
            if format == "csv":
                self._export_csv(export_data, filepath)
            elif format == "json":
                self._export_json(export_data, filepath)
            elif format == "xlsx":
                self._export_xlsx(export_data, filepath)
            else:
                raise ValueError(f"Unsupported format: {format}")
            
            return filepath
            
        except Exception as e:
            print(f"Error exporting applications: {e}")
            raise
    
    async def _get_filtered_applications(
        self,
        user_id: UUID,
        filters: Optional[DashboardFilters],
        db: AsyncSession,
    ) -> List[Application]:
        """Get applications with applied filters."""
        query = (
            select(Application)
            .options(
                selectinload(Application.status_updates),
                selectinload(Application.key_dates),
                selectinload(Application.contacts),
            )
            .where(Application.user_id == user_id)
        )
        
        if filters:
            # Apply status filter
            if filters.status:
                query = query.where(Application.current_status.in_(filters.status))
            
            # Apply company filter
            if filters.companies:
                company_conditions = [
                    Application.company_name.ilike(f"%{company}%") 
                    for company in filters.companies
                ]
                query = query.where(or_(*company_conditions))
            
            # Apply date range filter
            if filters.date_from:
                query = query.where(Application.application_date >= filters.date_from)
            if filters.date_to:
                query = query.where(Application.application_date <= filters.date_to)
            
            # Apply location filter
            if filters.location:
                location_conditions = or_(
                    Application.location_city.ilike(f"%{filters.location}%"),
                    Application.location_state.ilike(f"%{filters.location}%"),
                    Application.location_country.ilike(f"%{filters.location}%"),
                )
                query = query.where(location_conditions)
            
            # Apply remote filter
            if filters.remote_only:
                query = query.where(Application.location_remote == True)
            
            # Apply search filter
            if filters.search:
                search_conditions = or_(
                    Application.company_name.ilike(f"%{filters.search}%"),
                    Application.job_title.ilike(f"%{filters.search}%"),
                    Application.notes.ilike(f"%{filters.search}%"),
                )
                query = query.where(search_conditions)
        
        # Order by application date
        query = query.order_by(Application.application_date.desc())
        
        result = await db.execute(query)
        return result.scalars().all()
    
    async def _prepare_export_data(
        self,
        applications: List[Application],
        fields: Optional[List[str]],
        db: AsyncSession,
    ) -> List[Dict[str, Any]]:
        """Prepare application data for export."""
        export_data = []
        
        # Default fields if none specified
        if not fields:
            fields = [
                "company_name", "job_title", "application_date", "current_status",
                "source_platform", "location_city", "location_state", "location_country",
                "location_remote", "job_description_link", "salary_range", "notes",
                "created_at", "updated_at"
            ]
        
        for app in applications:
            row = {}
            
            # Basic application fields
            for field in fields:
                if hasattr(app, field):
                    value = getattr(app, field)
                    # Convert dates and enums to string
                    if hasattr(value, 'isoformat'):
                        value = value.isoformat()
                    elif hasattr(value, 'value'):
                        value = value.value
                    row[field] = value
            
            # Add related data if requested
            if "status_updates" in fields or "all" in fields:
                row["status_updates"] = [
                    {
                        "status": su.status.value,
                        "date": su.update_date.isoformat(),
                        "notes": su.notes,
                        "created_by": su.created_by,
                    }
                    for su in app.status_updates
                ]
            
            if "key_dates" in fields or "all" in fields:
                row["key_dates"] = [
                    {
                        "type": kd.date_type,
                        "date": kd.date_value.isoformat(),
                        "time": kd.time_value.isoformat() if kd.time_value else None,
                        "details": kd.details,
                        "completed": kd.is_completed,
                    }
                    for kd in app.key_dates
                ]
            
            if "contacts" in fields or "all" in fields:
                row["contacts"] = [
                    {
                        "name": contact.name,
                        "email": contact.email,
                        "phone": contact.phone,
                        "role": contact.role,
                        "company": contact.company,
                        "notes": contact.notes,
                    }
                    for contact in app.contacts
                ]
            
            # Add computed fields
            row["total_status_updates"] = len(app.status_updates)
            row["total_key_dates"] = len(app.key_dates)
            row["total_contacts"] = len(app.contacts)
            
            # Calculate days since application
            if app.application_date:
                days_since = (datetime.now().date() - app.application_date).days
                row["days_since_application"] = days_since
            
            export_data.append(row)
        
        return export_data
    
    def _export_csv(self, data: List[Dict[str, Any]], filepath: str):
        """Export data to CSV format."""
        if not data:
            # Create empty CSV with headers
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["No data to export"])
            return
        
        # Flatten nested data for CSV
        flattened_data = []
        for row in data:
            flattened_row = {}
            for key, value in row.items():
                if isinstance(value, list):
                    # Convert lists to JSON strings for CSV
                    flattened_row[key] = json.dumps(value) if value else ""
                elif isinstance(value, dict):
                    # Convert dicts to JSON strings for CSV
                    flattened_row[key] = json.dumps(value)
                else:
                    flattened_row[key] = value
            flattened_data.append(flattened_row)
        
        # Write CSV
        fieldnames = flattened_data[0].keys()
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(flattened_data)
    
    def _export_json(self, data: List[Dict[str, Any]], filepath: str):
        """Export data to JSON format."""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump({
                "export_date": datetime.now().isoformat(),
                "total_records": len(data),
                "applications": data
            }, f, indent=2, default=str)
    
    def _export_xlsx(self, data: List[Dict[str, Any]], filepath: str):
        """Export data to Excel format."""
        if not data:
            # Create empty Excel file
            df = pd.DataFrame({"Message": ["No data to export"]})
            df.to_excel(filepath, index=False)
            return
        
        # Create multiple sheets for different data types
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # Main applications sheet
            main_data = []
            for row in data:
                main_row = {k: v for k, v in row.items() 
                           if not isinstance(v, (list, dict))}
                main_data.append(main_row)
            
            df_main = pd.DataFrame(main_data)
            df_main.to_excel(writer, sheet_name='Applications', index=False)
            
            # Status updates sheet
            status_data = []
            for i, row in enumerate(data):
                if "status_updates" in row and row["status_updates"]:
                    for su in row["status_updates"]:
                        status_row = {
                            "application_index": i,
                            "company": row.get("company_name", ""),
                            "job_title": row.get("job_title", ""),
                            **su
                        }
                        status_data.append(status_row)
            
            if status_data:
                df_status = pd.DataFrame(status_data)
                df_status.to_excel(writer, sheet_name='Status Updates', index=False)
            
            # Key dates sheet
            dates_data = []
            for i, row in enumerate(data):
                if "key_dates" in row and row["key_dates"]:
                    for kd in row["key_dates"]:
                        date_row = {
                            "application_index": i,
                            "company": row.get("company_name", ""),
                            "job_title": row.get("job_title", ""),
                            **kd
                        }
                        dates_data.append(date_row)
            
            if dates_data:
                df_dates = pd.DataFrame(dates_data)
                df_dates.to_excel(writer, sheet_name='Key Dates', index=False)
            
            # Contacts sheet
            contacts_data = []
            for i, row in enumerate(data):
                if "contacts" in row and row["contacts"]:
                    for contact in row["contacts"]:
                        contact_row = {
                            "application_index": i,
                            "company": row.get("company_name", ""),
                            "job_title": row.get("job_title", ""),
                            **contact
                        }
                        contacts_data.append(contact_row)
            
            if contacts_data:
                df_contacts = pd.DataFrame(contacts_data)
                df_contacts.to_excel(writer, sheet_name='Contacts', index=False)
    
    def get_export_file(self, filepath: str) -> bytes:
        """Get export file content as bytes."""
        try:
            with open(filepath, 'rb') as f:
                return f.read()
        except FileNotFoundError:
            raise FileNotFoundError(f"Export file not found: {filepath}")
    
    def cleanup_old_exports(self, days_old: int = 7):
        """Clean up export files older than specified days."""
        try:
            import glob
            from pathlib import Path
            
            cutoff_time = datetime.now().timestamp() - (days_old * 24 * 3600)
            
            for filepath in glob.glob(os.path.join(self.export_dir, "*")):
                file_path = Path(filepath)
                if file_path.stat().st_mtime < cutoff_time:
                    file_path.unlink()
                    print(f"Deleted old export file: {filepath}")
        
        except Exception as e:
            print(f"Error cleaning up exports: {e}")


# Global export service instance
export_service = ExportService()



