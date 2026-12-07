"""A4 business card imposition, 90 x 50 mm, without watermarks."""
import math
import fitz

MM=72/25.4
W,H=210*MM,297*MM
CARD_W,CARD_H=90*MM,50*MM
GAP=2*MM
X=(W-2*CARD_W-GAP)/2
Y=(H-5*CARD_H-4*GAP)/2

def card_rect(slot,reverse=False,flip='long'):
    row,col=divmod(slot,2)
    if reverse:
        if flip=='long':col=1-col
        else:row=4-row
    x=X+col*(CARD_W+GAP)
    y=Y+row*(CARD_H+GAP)
    return fitz.Rect(x,y,x+CARD_W,y+CARD_H)

def crop_marks(page,rect):
    d=.35*MM
    l=.8*MM
    for x,sign in ((rect.x0,-1),(rect.x1,1)):
        for y,ysign in ((rect.y0,-1),(rect.y1,1)):
            page.draw_line((x+sign*d,y),(x+sign*(d+l),y),color=(0,0,0),width=.25)
            page.draw_line((x,y+ysign*d),(x,y+ysign*(d+l)),color=(0,0,0),width=.25)

def invitation_rect(slot,reverse=False,flip='long'):
    # A4 landscape, two upright 100 x 150 mm invitations.
    if reverse and flip=='short':slot=1-slot
    x=(H-202*MM)/2+slot*102*MM
    y=(W-150*MM)/2
    return fitz.Rect(x,y,x+100*MM,y+150*MM)

def certificate_rect(slot,reverse=False,flip='long'):
    # Center one full-size A5 landscape certificate on A4 landscape;
    # leave safe margins for a non-borderless printer and crop marks.
    x=(H-210*MM)/2
    y=(W-148*MM)/2
    return fitz.Rect(x,y,x+210*MM,y+148*MM)

def sticker_rect(slot,reverse=False,flip='long'):
    # 3 columns × 5 rows of 50 mm squares with 2 mm gaps.
    row,col=divmod(slot,3)
    if reverse:
        if flip=='long':col=2-col
        else:row=4-row
    x=(W-154*MM)/2+col*52*MM
    y=(H-258*MM)/2+row*52*MM
    return fitz.Rect(x,y,x+50*MM,y+50*MM)

def studio_tag_rect(slot,reverse=False,flip='long'):
    row,col=divmod(slot,3)
    if reverse:
        if flip=='long':col=2-col
        else:row=2-row
    x=(W-154*MM)/2+col*52*MM
    y=(H-274*MM)/2+row*92*MM
    return fitz.Rect(x,y,x+50*MM,y+90*MM)

def studio_wrapper_rect(slot,reverse=False,flip='long'):
    x=(W-180*MM)/2
    y=(H-150*MM)/2
    return fitz.Rect(x,y,x+180*MM,y+150*MM)

def studio_a4_rect(slot,reverse=False,flip='long'):
    return fitz.Rect(0,0,W,H)

def make_pdf(sources,quantity,mode='both',flip='long',start=1,count=100,marks=True,product='card'):
    if product not in ('card','invitation','certificate','sticker','studio_tag','studio_wrapper','studio_a4'):raise ValueError('Неизвестный формат')
    per_sheet={'card':10,'invitation':2,'certificate':1,'sticker':15,'studio_tag':9,'studio_wrapper':1,'studio_a4':1}[product]
    page_w,page_h=(H,W) if product in ('invitation','certificate') else (W,H)
    slot_rect={'card':card_rect,'invitation':invitation_rect,'certificate':certificate_rect,'sticker':sticker_rect,'studio_tag':studio_tag_rect,'studio_wrapper':studio_wrapper_rect,'studio_a4':studio_a4_rect}[product]
    if not 1<=quantity<=10000 or flip not in ('long','short') or mode not in ('front','back','both'):
        raise ValueError('Некорректные настройки печати')
    sides=['front','back'] if mode=='both' else [mode]
    if any(side not in sources for side in sides):raise ValueError('В заказе отсутствует выбранная сторона')
    total=math.ceil(quantity/per_sheet)
    if not 1<=start<=total or not 1<=count<=100:raise ValueError('Некорректный диапазон листов')
    docs={}
    xrefs={}
    out=fitz.open()
    try:
        for side in sides:
            kind,raw,pno=sources[side]
            if kind=='pdf':
                doc=fitz.open(stream=raw,filetype='pdf')
                docs[side]=doc
                if doc.needs_pass or not 0<=pno<len(doc):raise ValueError('PDF защищён или не содержит нужную страницу')
        for sheet in range(start-1,min(total,start-1+count)):
            n=min(per_sheet,quantity-sheet*per_sheet)
            for side in sides:
                page=out.new_page(width=page_w,height=page_h)
                reverse=side=='back' and 'front' in sources
                kind,raw,pno=sources[side]
                for slot in range(n):
                    rect=slot_rect(slot,reverse,flip)
                    if kind=='pdf':
                        page.show_pdf_page(rect,docs[side],pno,keep_proportion=True)
                    elif side in xrefs:
                        page.insert_image(rect,xref=xrefs[side],keep_proportion=True)
                    else:
                        xrefs[side]=page.insert_image(rect,stream=raw,keep_proportion=True)
                    if marks and product!='studio_a4':crop_marks(page,rect)
        out.set_metadata({'title':'GID PRINT STUDIO — A4 '+({'card':'90 x 50 mm','invitation':'100 x 150 mm','certificate':'210 x 148 mm','sticker':'50 x 50 mm','studio_tag':'50 x 90 mm','studio_wrapper':'180 x 150 mm','studio_a4':'210 x 297 mm'}[product]),'creator':'GID Print Studio'})
        return out.tobytes(garbage=3,deflate=True)
    finally:
        out.close()
        for doc in docs.values():doc.close()
