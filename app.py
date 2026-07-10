from aiohttp import web
from datetime import datetime

advertisements = {}
id_counter = 1

async def get_advertisement(request):
    ad_id = int(request.match_info['ad_id'])

    ad = advertisements.get(ad_id)
    if not ad:
        return web.json_response({'error': 'Объявление не найдено'}, status=404)

    return web.json_response(ad, status=200)

async def create_advertisement(request):
    global id_counter

    try:
        data = await request.json()
    except Exception:
        return web.json_response({'error': 'Неверный формат данных'}, status=400)

    if not data or 'title' not in data or 'description' not in data or 'owner' not in data:
        return web.json_response({'error': 'Отсутствуют обязательные поля'}, status=400)

    new_ad = {
        'id': id_counter,
        'title': data['title'],
        'description': data['description'],
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'owner': data['owner']
    }

    advertisements[id_counter] = new_ad
    id_counter += 1

    return web.json_response(new_ad, status=201)

async def edit_advertisement(request):
    ad_id = int(request.match_info['ad_id'])
    ad = advertisements.get(ad_id)

    if not ad:
        return web.json_response({'error': 'Объявление не найдено'}, status=404)

    try:
        data = await request.json()
    except Exception:
        return web.json_response({'error': 'Неверный формат данных'}, status=400)

    if 'title' in data:
        ad['title'] = data['title']
    if 'description' in data:
        ad['description'] = data['description']
    if 'owner' in data:
        ad['owner'] = data['owner']

    return web.json_response(ad, status=200)

async def delete_advertisement(request):
    ad_id = int(request.match_info['ad_id'])

    if ad_id not in advertisements:
        return web.json_response({'error': 'Объявление не найдено'}, status=404)

    del advertisements[ad_id]
    return web.json_response({'status': 'Успешно удалено'}, status=200)

app = web.Application()

app.router.add_get('/advertisements/{ad_id}', get_advertisement)
app.router.add_post('/advertisements', create_advertisement)
app.router.add_patch('/advertisements/{ad_id}', edit_advertisement)
app.router.add_delete('/advertisements/{ad_id}', delete_advertisement)

if __name__ == '__main__':
    web.run_app(app, port=8080)
