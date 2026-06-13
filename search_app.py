import warnings
warnings.filterwarnings("ignore", category=Warning)

import streamlit as st
import requests
import csv
from datetime import datetime, timedelta
import os

st.set_page_config(page_title="X Advanced Search Tool", page_icon="🔍", layout="wide")
st.title("🔍 X Advanced Search Tool")
st.markdown("**@homyu07** の検索機能をWebアプリ化しました！")

# Bearer Token入力（初回のみ）
if "bearer" not in st.session_state:
    st.session_state.bearer = os.getenv("X_BEARER_TOKEN", "")

bearer = st.text_input("X Bearer Token", value=st.session_state.bearer, type="password")

if not bearer:
    st.warning("Bearer Tokenを入力してください")
    st.stop()

def search_tweets(query, max_results=50, days_ago=7):
    headers = {"Authorization": f"Bearer {bearer}"}
    now = datetime.utcnow()
    end_time = (now - timedelta(seconds=15)).strftime("%Y-%m-%dT%H:%M:%SZ")
    start_time = (now - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")

    params = {
        "query": query,
        "max_results": max_results,
        "start_time": start_time,
        "end_time": end_time,
        "tweet.fields": "created_at,public_metrics,author_id,lang",
        "expansions": "author_id",
        "user.fields": "username,name"
    }

    resp = requests.get("https://api.x.com/2/tweets/search/recent", headers=headers, params=params)
    
    if resp.status_code == 200:
        return resp.json()
    else:
        st.error(f"APIエラー: {resp.status_code}\n{resp.text}")
        return None

# UI
col1, col2 = st.columns([3, 1])
with col1:
    query = st.text_input("検索クエリ", placeholder='"ぬこぬこ" OR "ナル先生" lang:ja', value='"ぬこぬこ"')
with col2:
    days = st.number_input("過去何日間", min_value=1, max_value=7, value=7)

if st.button("🔍 検索実行", type="primary"):
    with st.spinner("検索中..."):
        data = search_tweets(query, days_ago=days)
        
        if data and "data" in data and data["data"]:
            tweets = data["data"]
            st.success(f"✅ {len(tweets)}件 見つかりました！")
            
            # 結果表示
            for tweet in tweets[:20]:  # 20件まで表示
                metrics = tweet.get("public_metrics", {})
                created = tweet.get("created_at", "")[:16].replace("T", " ")
                username = next((u["username"] for u in data.get("includes", {}).get("users", []) 
                               if u["id"] == tweet["author_id"]), "unknown")
                
                st.markdown(f"**@{username}** ・ {created}")
                st.write(tweet["text"])
                st.caption(f"❤️ {metrics.get('like_count',0)} | 🔁 {metrics.get('retweet_count',0)}")
                st.divider()
            
            # CSVダウンロード
            if st.button("📥 CSVでダウンロード"):
                users = {u["id"]: u["username"] for u in data.get("includes", {}).get("users", [])}
                csv_data = []
                for tweet in tweets:
                    metrics = tweet.get("public_metrics", {})
                    csv_data.append([
                        tweet.get("created_at"),
                        users.get(tweet.get("author_id"), ""),
                        tweet["text"].replace("\n", " "),
                        metrics.get("like_count", 0),
                        metrics.get("retweet_count", 0),
                        f"https://x.com/i/web/status/{tweet['id']}"
                    ])
                
                csv_str = "日時,ユーザー,テキスト,いいね,RT,URL\n"
                for row in csv_data:
                    csv_str += ",".join([str(x) for x in row]) + "\n"
                
                st.download_button(
                    label="CSVファイルをダウンロード",
                    data=csv_str,
                    file_name=f"x_search_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv"
                )
        else:
            st.info("結果が見つかりませんでした")

st.caption("※ 過去7日間のみ検索可能 | クレジット残高に注意")