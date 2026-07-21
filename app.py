import os
import asyncpg
from aiohttp import web
from datetime import datetime


async def init_db(app):
    user = os.getenv('DB_USER', 'ads_user')
    password = os.getenv('DB_PASSWORD', 'ads_password')
    database = os.getenv('DB_NAME', 'ads_db')
    host = os.getenv('DB_HOST', '127.0.0.1')
    port = os.getenv('DB_PORT', '5432')

    dsn = f'postgresql://{user}:{password}@{host}:{port}/{database}'
    app['db'] = await asyncpg.create_pool(dsn=dsn)

    async with app['db'].acquire() as conn:
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS advertisements (
                id SERIAL PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                description TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL,
                owner VARCHAR(100) NOT NULL
            )
        ''')

async def close_db(app):
    await app['db'].close()

async def get_advertisement(request):
    ad_id = int(request.match_info['ad_id'])

    async with request.app['db'].acquire() as conn:
        row = await conn.fetchrow('SELECT * FROM advertisements WHERE id = $1', ad_id)

    if not row:
        return web.json_response({'error': 'Объявление не найдено'}, status=404)

    ad = dict(row)
    ad['created_at'] = ad['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    return web.json_response(ad, status=200)

async def create_advertisement(request):
    try:
        data = await request.json()
    except Exception:
        return web.json_response({'error': 'Неверный формат данных'}, status=400)

    if not data or 'title' not in data or 'description' not in data or 'owner' not in data:
        return web.json_response({'error': 'Отсутствуют обязательные поля'}, status=400)

    created_at = datetime.now()

    async with request.app['db'].acquire() as conn:
        ad_id = await conn.fetchval(
            'INSERT INTO advertisements (title, description, created_at, owner) VALUES ($1, $2, $3, $4) RETURNING id',
            data['title'], data['description'], created_at, data['owner']
        )
        row = await conn.fetchrow('SELECT * FROM advertisements WHERE id = $1', ad_id)

    new_ad = dict(row)
    new_ad['created_at'] = new_ad['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    return web.json_response(new_ad, status=201)

async def edit_advertisement(request):
    ad_id = int(request.match_info['ad_id'])

    try:
        data = await request.json()
    except Exception:
        return web.json_response({'error': 'Неверный формат данных'}, status=400)

    async with request.app['db'].acquire() as conn:
        row = await conn.fetchrow('SELECT id FROM advertisements WHERE id = $1', ad_id)
        if not row:
            return web.json_response({'error': 'Объявление не найдено'}, status=404)

        fields_to_update = []
        values = []

        if 'title' in data:
            values.append(data['title'])
            fields_to_update.append(f'title = ${len(values)}')
        if 'description' in data:
            values.append(data['description'])
            fields_to_update.append(f'description = ${len(values)}')
        if 'owner' in data:
            values.append(data['owner'])
            fields_to_update.append(f'owner = ${len(values)}')

        if fields_to_update:
            values.append(ad_id)
            query = f"UPDATE advertisements SET {', '.join(fields_to_update)} WHERE id = ${len(values)} RETURNING *"
            updated_row = await conn.fetchrow(query, *values)
        else:
            updated_row = await conn.fetchrow('SELECT * FROM advertisements WHERE id = $1', ad_id)

    updated_ad = dict(updated_row)
    updated_ad['created_at'] = updated_ad['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    return web.json_response(updated_ad, status=200)

async def delete_advertisement(request):
    ad_id = int(request.match_info['ad_id'])

    async with request.app['db'].acquire() as conn:
        row = await conn.fetchrow('SELECT id FROM advertisements WHERE id = $1', ad_id)
        if not row:
            return web.json_response({'error': 'Объявление не найдено'}, status=404)

        await conn.execute('DELETE FROM advertisements WHERE id = $1', ad_id)

    return web.json_response({'status': 'Успешно удалено'}, status=200)

app = web.Application()

app.on_startup.append(init_db)
app.on_cleanup.append(close_db)

app.router.add_get('/advertisements/{ad_id}', get_advertisement)
app.router.add_post('/advertisements', create_advertisement)
app.router.add_patch('/advertisements/{ad_id}', edit_advertisement)
app.router.add_delete('/advertisements/{ad_id}', delete_advertisement)

if __name__ == '__main__':
    web.run_app(app, port=8080)
