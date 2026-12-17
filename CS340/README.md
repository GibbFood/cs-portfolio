# Grazioso Salvare Rescue Dashboard

Tin Nguyen | CS 340: Client/Server Development

This dashboard helps Grazioso Salvare explore Austin Animal Center records and identify dogs for a closer review. An advisor can choose a rescue profile, compare the matching records in a table, and select an animal to see its recorded location.

- [Final dashboard notebook](ProjectTwoDashboard_Public.ipynb)
- [Project Two README with setup instructions and screenshots](CS340_ProjectTwo_README.docx)
- [Reusable MongoDB CRUD module](CRUD_Python_Module.py)

**Portfolio setup note:** This version reads the MongoDB password from the `AAC_PASSWORD` environment variable instead of storing it in the notebook. Set it before starting Jupyter, use an account with access to the `aac` database, and run the notebook cells in order. The default username is `aacuser`; set `AAC_USERNAME` to use another account.

## How do I write maintainable, readable, and adaptable programs?

I separate the work of retrieving data from the work of presenting it. In Project One, I put the database operations in the AnimalShelter class. In Project Two, the dashboard could call its read method with a filter instead of opening a new database connection in each widget. Keeping the rescue rules in a separate helper also gave me one place to change an age cutoff and test it without starting the dashboard. I could reuse the same CRUD module in a command-line tool that produces a weekly list for shelter staff.

## How do I approach a problem as a computer scientist?

I start with a decision the client needs to make and translate it into conditions I can test. For the disaster rescue profile, for example, I needed the breed, sex, and age conditions to hold for the same dog. I would miss a real requirement if I tested only a typical age and never checked whether dogs exactly 20 or 300 weeks old were included. Unlike a stand-alone assignment, this project also required the database, table, chart, and map to agree after someone changed a filter. For another client, I would inspect sample records, confirm units and missing-value rules with the client, and test a handful of agreed examples before building the interface.

## What do computer scientists do, and why does it matter?

Computer scientists turn a practical question into a process people can repeat and check. For Grazioso Salvare, manually scanning thousands of records would make it easy to overlook a candidate or apply the criteria inconsistently. The dashboard gives staff a shortlist and lets them inspect the individual records behind it. A match means a dog meets the recorded screening criteria, not that the dog is ready for rescue work. That distinction keeps the final assessment with the trainers.
